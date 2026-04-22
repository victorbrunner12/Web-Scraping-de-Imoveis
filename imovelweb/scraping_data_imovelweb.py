import random
from utils.playwright_abstract import PlaywrightAbstract
from utils.beautiful_soup_abstract import BeautifulSoupAbstract


class ImovelwebClass:
    def __init__(self):
        self.url_imovel_web_sp = "https://www.imovelweb.com.br/casas-venda-sao-paulo-sp-pagina-{NUMERO}.html"
        self.playwright = None
        self.browser = None
        self.page = None
        self.soup = None
        self.html_page = None
        self.pl = None
        self.MAX_PAGES_PER_RUN = 10
        self.NEXT_PAGE_SELECTOR = 'a[data-qa="PAGING_NEXT"]'

    async def main_scraping_imovelweb(self):
        try:
            self.pl = PlaywrightAbstract(headless=False)
            self.playwright, self.browser, self.page = await self.pl.start()

            await self.page.goto(url=self.url_imovel_web_sp)

            for page_number in range(1, self.MAX_PAGES_PER_RUN + 1):
                await self.page.wait_for_timeout(random.randint(2500, 6000))
                await self.pl.human_movements()

                self.html_page = await self.page.content()

                self.get_soup_of_html()

                if self.is_blocked():
                    print("⚠️ Cloudflare detectado. Encerrando scraping.")
                    break

                # Scraping
                self.scroll_to_bottom()

                await self.pl.human_movements()

                next_button = await self.page.locator(self.NEXT_PAGE_SELECTOR)

                if next_button.is_visible() and next_button.is_enabled():
                    await next_button.scroll_into_view_if_needed()
                    await self.page.wait_for_timeout(random.randint(800, 1500))
                    await next_button.click()
                else:
                    print("Botão de próxima página não disponível")

                await self.page.wait_for_timeout(random.randint(5000, 9000))
        except Exception as ex:
            print(f"Error on main scraping imovelweb: {ex}")

    async def scroll_to_bottom(self, step=800, min_wait=800, max_wait=1800, max_idle_rounds=3):
        """
        Scrolla até o final REAL da página, tolerando lazy-load.
        """

        idle_rounds = 0
        last_height = self.page.evaluate("document.body.scrollHeight")

        while idle_rounds < max_idle_rounds:
            # scroll progressivo
            await self.page.evaluate(f"window.scrollBy(0, {step})")
            await self.page.wait_for_timeout(random.randint(min_wait, max_wait))

            self.pl.human_movements()

            new_height = await self.page.evaluate("document.body.scrollHeight")

            if new_height == last_height:
                idle_rounds += 1
            else:
                idle_rounds = 0
                last_height = new_height

        # garante scroll final absoluto
        await self.page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        await self.page.wait_for_timeout(random.randint(1200, 2500))

    def is_blocked(self) -> bool:
        """
        Detecta bloqueio do Cloudflare via conteúdo da página
        """
        if not self.soup:
            return False

        page_text = self.soup.get_text(separator=" ", strip=True).lower()

        block_signals = [
            "verificando se você é humano",
            "checking your browser",
            "precisa revisar a segurança da sua conexão",
            "cloudflare",
        ]

        return any(signal in page_text for signal in block_signals)

    def get_soup_of_html(self):
        try:
            self.soup = BeautifulSoupAbstract().create_soup(
                content_data=self.html_page
            )
        except Exception as ex:
            print(f"Error to get data from imovelweb: {ex}")
