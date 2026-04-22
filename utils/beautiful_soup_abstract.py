from bs4 import BeautifulSoup


class BeautifulSoupAbstract:
    def __init__(self):
        self.soup = None

    def create_soup(self, content_data: str):
        try:
            self.soup = BeautifulSoup(content_data, "html.parser")

            return self.soup
        except Exception as ex:
            print(f"Error to create soup of bs4: {ex}")