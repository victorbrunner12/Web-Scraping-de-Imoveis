import re
import random
import asyncio
from utils.playwright_abstract import PlaywrightAbstract
from utils.beautiful_soup_abstract import BeautifulSoupAbstract
from database.sqlite_save import save_properties


class VivaRealZapImoveisClass:
    def __init__(self, queue: asyncio.Queue):
        self.playwright = None
        self.browser = None
        self.page = None
        self.soup = None
        self.html_page = None
        self.pl = None
        self.website = None
        self.queue = queue
        self.NEXT_PAGE_SELECTOR = 'a[aria-label="próxima página"]'
        self.viva_real_zap_imoveis_data = []
        self.websites_to_scrape = [
                {
                    "website": "vivareal",
                    "url_2": "https://www.vivareal.com.br/venda/sp/sao-paulo/casa_residencial/"
                             "?transacao=venda&onde=%2CS%C3%A3o+Paulo%2CS%C3%A3o+Paulo%2C%2C%2C%2C%2C"
                             "city%2CBR%3ESao+Paulo%3ENULL%3ESao+Paulo%2C-23.555771%2C-46.639557%2C&"
                             "tipos=casa_residencial&origem=busca-recente",
                    "url": "https://www.vivareal.com.br/venda/sp/sao-paulo/apartamento_residencial/1-quarto/"
                           "?transacao=venda&onde=%2CS%C3%A3o+Paulo%2CS%C3%A3o+Paulo%2C%2C%2C%2C%2C"
                           "city%2CBR%3ESao+Paulo%3ENULL%3ESao+Paulo%2C-23.555771%2C-46.639557%2C&"
                           "tipos=apartamento_residencial&banheiros=1%2C2%2C3%2C4&quartos=1%2C2%2C3%2C4&"
                           "vagas=1%2C2%2C3%2C4&precoMaximo=10000000&precoMinimo=300000&"
                           "precoMaximoCondo=2500&areaMaxima=300&areaMinima=30"
                },
                {
                    "website": "zapimoveis",
                    "url_2": "https://www.zapimoveis.com.br/venda/casas/sp+sao-paulo/"
                           "?transacao=venda&onde=%2CS%C3%A3o+Paulo%2CS%C3%A3o+Paulo%2C%2C%2C%2C%2C"
                           "city%2CBR%3ESao+Paulo%3ENULL%3ESao+Paulo%2C-23.555771%2C-46.639557%2C&"
                           "tipos=casa_residencial",
                    "url": "https://www.zapimoveis.com.br/venda/apartamentos/sp+sao-paulo/1-quarto/?transacao=venda&onde=%2CS%C3%A3o+Paulo%2CS%C3%A3o+Paulo%2C%2C%2C%2C%2Ccity%2CBR%3ESao+Paulo%3ENULL%3ESao+Paulo%2C-23.555771%2C-46.639557%2C&tipos=apartamento_residencial&banheiros=1%2C2%2C3%2C4&quartos=1%2C2%2C3%2C4&vagas=1%2C2%2C3%2C4&precoMaximo=10000000&precoMinimo=300000&precoMaximoCondo=2500&areaMaxima=300&areaMinima=30"
                }
            ]

    async def main_scraping_viva_real_zap_imoveis(self):
        try:
            self.pl = PlaywrightAbstract(headless=False)
            self.playwright, self.browser, self.page = await self.pl.start()

            for website_data in self.websites_to_scrape:
                self.website = website_data.get("website", None)

                url = website_data.get("url", None)
                if not url:
                    print("Error, url not found.")
                    break

                await self.page.goto(url=url)

                await self.pl.human_movements()

                for page_number in range(1, 10001):
                    self.html_page = await self.page.content()

                    self.get_soup_of_html()

                    if self.no_more_results():
                        print(f"🏁 Scraping finished at page {page_number}")
                        break

                    await self.page.wait_for_timeout(random.randint(2500, 6000))

                    if self.is_blocked():
                        print("⚠️ Cloudflare detectado. Encerrando scraping.")
                        break

                    list_of_houses = self.get_property_cards()

                    if not list_of_houses:
                        print("⚠No property cards found. Possible layout change.")
                        break

                    for house in list_of_houses:
                        await self.pl.human_movements()

                        description, url_house = self.get_description_and_url(card=house)
                        location_house = self.get_location(card=house)
                        street_address = self.get_street_name(card=house)

                        property_details = self.get_property_details(card=house)

                        house_price = self.get_property_price(card=house)

                        self.viva_real_zap_imoveis_data.append(
                            {
                                "website": self.website,
                                "description": description,
                                "url_house": url_house,
                                "location_house": location_house,
                                "street_address": street_address,
                                "area_m2": property_details["area_m2"],
                                "bedrooms": property_details["bedrooms"],
                                "bathrooms": property_details["bathrooms"],
                                "parking_spaces": property_details["parking_spaces"],
                                "house_price": house_price,
                            }
                        )

                    await self.scroll_to_bottom()
                    await self.pl.human_movements()

                    next_button = self.page.locator(self.NEXT_PAGE_SELECTOR)

                    if next_button.is_visible() and next_button.is_enabled():
                        await next_button.scroll_into_view_if_needed()
                        await self.page.wait_for_timeout(random.randint(800, 1500))
                        await next_button.click()
                    else:
                        print("Next page button not found")

                    await self.page.wait_for_timeout(random.randint(5000, 9000))
                    await self.pl.human_movements()

            for item in self.viva_real_zap_imoveis_data:
                await self.queue.put(item)

            await self.pl.stop()
        except Exception as ex:
            print(f"Error on main scraping imovelweb: {ex}")

    def no_more_results(self) -> bool:
        """
        Verifica se a página indica que não há mais imóveis disponíveis
        """
        try:
            h2_no_results = self.soup.find(
                "h2",
                string=lambda text: text
                                    and "Não encontramos imóveis" in text
            )

            if h2_no_results:
                print("No more properties found. End of pagination reached.")
                return True

            return False

        except Exception as ex:
            print(f"Error checking end of results: {ex}")
            return False

    def save_houses_sqlite(self):
        try:
            save_properties(
                data=self.viva_real_zap_imoveis_data,
            )
        except Exception as ex:
            print(f"Error to save houses sqlite: {ex}")

    def get_property_price(self, card):
        """
        Extrai o valor do imóvel (int), ex: 1500000
        """
        try:
            price_container = card.find(
                "div",
                {"data-cy": "rp-cardProperty-price-txt"}
            )

            if not price_container:
                return None

            price_tag = price_container.find("p")

            if not price_tag:
                return None

            price_text = price_tag.get_text(strip=True)

            # remove tudo que não for número
            price = re.sub(r"[^\d]", "", price_text)

            if not price:
                print(f"Preço está vazio ou invalido: {price_text}")
                return None

            return int(price)

        except Exception as ex:
            print(f"Erro ao extrair preço do imóvel: {ex}")
            return None

    def get_property_details(self, card):
        """
        Extrai metragem, quartos, banheiros e vagas do card
        """

        def extract_number(tag):
            if not tag:
                return None
            text = tag.get_text(strip=True)
            numbers = re.findall(r"\d+", text)
            return int(numbers[0]) if numbers else None

        try:
            area = extract_number(
                card.find("li", {"data-cy": "rp-cardProperty-propertyArea-txt"})
            )

            bedrooms = extract_number(
                card.find("li", {"data-cy": "rp-cardProperty-bedroomQuantity-txt"})
            )

            bathrooms = extract_number(
                card.find("li", {"data-cy": "rp-cardProperty-bathroomQuantity-txt"})
            )

            parking_spaces = extract_number(
                card.find("li", {"data-cy": "rp-cardProperty-parkingSpacesQuantity-txt"})
            )

            return {
                "area_m2": area,
                "bedrooms": bedrooms,
                "bathrooms": bathrooms,
                "parking_spaces": parking_spaces,
            }

        except Exception as ex:
            print(f"Erro ao extrair detalhes do imóvel: {ex}")
            return {
                "area_m2": None,
                "bedrooms": None,
                "bathrooms": None,
                "parking_spaces": None,
            }

    def get_street_name(self, card):
        """
        Extrai nome da rua do imóvel
        """
        try:
            street_tag = card.find(
                "p",
                {"data-cy": "rp-cardProperty-street-txt"}
            )

            if not street_tag:
                return None

            street = street_tag.get_text(strip=True)

            return street

        except Exception as ex:
            print(f"Erro ao extrair rua: {ex}")
            return None

    def get_location(self, card):
        """
        Extrai apenas bairro e cidade do imóvel
        Ex: 'Vila Maria Alta, São Paulo'
        """
        try:
            location_tag = card.find(
                "h2",
                {"data-cy": "rp-cardProperty-location-txt"}
            )

            if not location_tag:
                return None

            # pega apenas o texto fora do <span>
            location = location_tag.contents[-1]

            if isinstance(location, str):
                return location.strip()

            return None

        except Exception as ex:
            print(f"Erro ao extrair localização: {ex}")
            return None

    def get_description_and_url(self, card):
        """
        Extrai descrição (title) e URL do imóvel
        """
        try:
            a_tag = card.find("a", href=True)

            if not a_tag:
                return None, None

            description = a_tag.get("title", "").strip()
            url = a_tag.get("href", "").strip()

            return description, url

        except Exception as ex:
            print(f"Erro ao extrair descrição e URL: {ex}")
            return None, None

    def get_total_imoveis(self) -> int | None:
        try:
            h1 = self.soup.find("h1", {"data-cy": "rp-searchTitle-txt"})

            if not h1:
                return None

            text = h1.get_text(strip=True)

            # extrai só o número (com pontos)
            match = re.search(r"([\d\.]+)", text)

            if not match:
                return None

            total = int(match.group(1).replace(".", ""))
            return total

        except Exception as ex:
            print(f"Erro ao obter total de imóveis: {ex}")
            return None

    def get_property_cards(self):
        """
        Retorna uma lista de <li> (cards de imóveis)
        """
        try:
            cards = self.soup.find_all("li", {"data-cy": "rp-property-cd"})
            return cards

        except Exception as ex:
            print(f"Erro ao obter cards de imóveis: {ex}")
            return []


    async def scroll_to_bottom(self, step=800, min_wait=800, max_wait=1800, max_idle_rounds=3):
        """
        Scrolla até o final REAL da página, tolerando lazy-load.
        """

        idle_rounds = 0
        last_height = await self.page.evaluate("document.body.scrollHeight")

        while idle_rounds < max_idle_rounds:
            # scroll progressivo
            await self.page.evaluate(f"window.scrollBy(0, {step})")
            await self.page.wait_for_timeout(random.randint(min_wait, max_wait))

            await self.pl.human_movements()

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