import re
import random
import asyncio
from urllib.parse import urljoin
from utils.playwright_abstract import PlaywrightAbstract
from utils.beautiful_soup_abstract import BeautifulSoupAbstract
from database.sqlite_save import save_properties

class QuintoAndarClass:
    def __init__(self, queue: asyncio.Queue):
        self.playwright = None
        self.browser = None
        self.page = None
        self.soup = None
        self.html_page = None
        self.pl = None
        self.queue = queue
        self.website = "quinto_andar"
        self.url_2 = "https://www.quintoandar.com.br/comprar/imovel/sao-paulo-sp-brasil/"
        self.url = ("https://www.quintoandar.com.br/comprar"
                    "/imovel/sao-paulo-sp-brasil/apartamento/1-quartos/de-30-a-300-m2/"
                    "de-300000-a-10000000-venda/de-0-a-2500-condo-iptu")
        self.SEE_MORE_SELECTOR = "button#see-more, button[data-testid='load-more-button']"
        self.PROPERTY_CARD_SELECTOR = "article, div[data-testid='property-card']"
        self.HOUSE_CARD_SELECTOR = '[data-testid="house-card-container"]'
        self.BUTTON_SELECTOR = 'button#see-more, button[data-testid="load-more-button"]'
        self.quinto_andar_data = []
        self._seen_houses = set()

    async def main_scraping_quinto_andar(self):
        try:
            self.pl = PlaywrightAbstract(headless=True)
            self.playwright, self.browser, self.page = await self.pl.start()

            await self.page.goto(url=self.url)

            await self.pl.human_movements()

            self.html_page = await self.page.content()

            self.get_soup_of_html()

            await self.page.wait_for_timeout(random.randint(2500, 6000))

            await self.click_ver_mais_scrape_data()

            await self.scrape_data_from_houses()

            for item in self.quinto_andar_data:
                await self.queue.put(item)

            await self.pl.stop()
        except Exception as ex:
            print(f"Error on main scraping imovelweb: {ex}")

    async def scrape_data_from_houses(self):
        try:
            self.html_page = await self.page.content()
            self.get_soup_of_html()

            list_of_houses = self.get_all_house_cards()

            if not list_of_houses:
                print("No property cards found. Possible layout change.")
                return []

            for house in list_of_houses:
                await self.pl.human_movements()

                quinto_andar_data = self.parse_quintoandar_card(card=house)

                url_house = quinto_andar_data.get("url_house")
                if not url_house:
                    continue

                if url_house in self._seen_houses:
                    print("Casa ja adicionada!!")
                    continue

                self._seen_houses.add(url_house)

                description = quinto_andar_data.get("description", None)
                location_house = quinto_andar_data.get("location_house", None)
                street_address = quinto_andar_data.get("street_address", None)
                area_m2 = quinto_andar_data.get("area_m2", None)
                bedrooms = quinto_andar_data.get("bedrooms", None)
                bathrooms = quinto_andar_data.get("bathrooms", None)
                parking_spaces = quinto_andar_data.get("parking_spaces", None)
                house_price = quinto_andar_data.get("house_price", None)

                self.quinto_andar_data.append(
                    {
                        "website": self.website,
                        "description": description,
                        "url_house": url_house,
                        "location_house": location_house,
                        "street_address": street_address,
                        "area_m2": area_m2,
                        "bedrooms": bedrooms,
                        "bathrooms": bathrooms,
                        "parking_spaces": parking_spaces,
                        "house_price": house_price,
                    }
                )
        except Exception as ex:
            print(f"Error to scrape data from houses: {ex}")

    def save_houses_sqlite(self):
        try:
            save_properties(
                data=self.quinto_andar_data,
            )
        except Exception as ex:
            print(f"Error to save houses sqlite: {ex}")

    def parse_quintoandar_card(self, card, base_url="https://www.quintoandar.com.br"):
        """
        Extrai dados de um card de imóvel do QuintoAndar (BeautifulSoup Tag)
        """

        data = {
            "url_house": None,
            "description": None,
            "location_house": None,
            "area_m2": None,
            "street_address": None,
            "house_price": None,
            "bedrooms": None,
            "parking_spaces": None,
        }

        # LINK + DESCRIPTION
        a_tag = card.find("a", href=True)

        if a_tag:
            data["url_house"] = urljoin(base_url, a_tag["href"])
            data["description"] = a_tag.get("title")

        # PRICE
        price_tag = card.select_one(
            "div.Cozy__CardTitle-Title p"
        )
        if price_tag:
            price_text = price_tag.get_text(strip=True)
            price_match = re.search(r"R\$\s*([\d\.]+)", price_text)
            if price_match:
                data["house_price"] = int(
                    price_match.group(1).replace(".", "")
                )

        # AREA + BEDROOMS
        amenities = card.select_one("h3.FindHouseCard_amenitiesText__QNzFn")
        if amenities:
            amenities_text = amenities.get_text(strip=True)

            area_match = re.search(r"(\d+)\s*m²", amenities_text)
            if area_match:
                data["area_m2"] = int(area_match.group(1))

            bedroom_match = re.search(r"(\d+)\s+quarto", amenities_text)
            if bedroom_match:
                data["bedrooms"] = int(bedroom_match.group(1))

        # ADDRESS LINE (Rua + Região + Cidade)
        address_tag = card.find(
            "h2",
            class_=re.compile("address|Ci-jp3")
        )

        if address_tag:
            address_text = address_tag.get_text(strip=True)

            # Example:
            # Rua Álvaro de Carvalho, Centro Histórico de São Paulo · São Paulo

            if "·" in address_text:
                left, city = address_text.split("·", 1)
                city = city.strip()

                if "," in left:
                    street, region = left.split(",", 1)
                    data["street_address"] = street.strip()
                    data["location_house"] = region.strip() + " - " + city
                else:
                    data["street_address"] = left.strip()

        return data

    def get_all_house_cards(self):
        """
        Retorna uma lista com todos os cards de imóveis carregados na página
        usando BeautifulSoup.
        """
        cards = self.soup.select(self.HOUSE_CARD_SELECTOR)

        print(f"Total de imóveis encontrados: {len(cards)}")
        return cards

    async def click_ver_mais_scrape_data(self, max_attempts=5000, test_clicks=None):
        """
        Clica no botão 'Ver mais' até ele deixar de existir ou parar de funcionar.
        - A cada clique no botão o código recupera dados da pagina atual.

        - test_clicks: limita o número de cliques (ex: 5) para testes
        """

        last_count = 0
        attempts_without_growth = 0
        clicks_done = 0

        for attempt in range(max_attempts):
            print(f"Tentative {attempt + 1}")

            await self.page.wait_for_selector(self.HOUSE_CARD_SELECTOR)

            current_cards = await self.page.locator(self.HOUSE_CARD_SELECTOR).count()
            print(f"Loaded cards: {current_cards}")

            if current_cards == last_count:
                attempts_without_growth += 1
            else:
                attempts_without_growth = 0

            last_count = current_cards

            if attempts_without_growth >= 3:
                print("No new houses to scrape")
                break

            # LIMITE DE TESTE
            if test_clicks is not None and clicks_done >= test_clicks:
                print(f"Test mode enabled: {test_clicks} clicks to stop the scroll")
                break

            button = self.page.locator(self.BUTTON_SELECTOR)

            if await button.count() == 0:
                print("'Ver mais' doesn't exist")
                break

            if not await button.is_visible():
                print("'Ver mais' button not found")
                break

            if not await button.is_enabled():
                print("'Ver mais' is disable")
                break

            text = (await button.inner_text()).lower()
            aria = ((await button.get_attribute("aria-label")) or "").lower()

            if "ver mais" not in text and "ver mais" not in aria:
                print(f"Unexpected text in button: '{text}' | aria-label: '{aria}'")
                break

            await button.scroll_into_view_if_needed()
            await self.page.wait_for_timeout(1200)

            await button.click()
            clicks_done += 1
            print(f"Click {clicks_done} done in 'Ver mais'")

            await self.page.wait_for_timeout(3000)

        print("End of process.")

        if test_clicks is None:
            print("Paused for 5 minutes to manually inspect...")
            await self.page.wait_for_timeout(300_000)

    def get_soup_of_html(self):
        try:
            self.soup = BeautifulSoupAbstract().create_soup(
                content_data=self.html_page
            )
        except Exception as ex:
            print(f"Error to get data from imovelweb: {ex}")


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