import random
from playwright.async_api import async_playwright


class PlaywrightAbstract:
    def __init__(self, headless: bool):
        self.headless = headless
        self.playwright = None
        self.browser = None
        self.page = None

    async def start(self):
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            headless=self.headless
        )
        self.context = await self.browser.new_context()
        self.page = await self.context.new_page()
        return self.playwright, self.browser, self.page

    async def stop(self):
        await self.browser.close()
        await self.playwright.stop()

    async def human_movements(self, min_ms=800, max_ms=2000):
        await self.page.mouse.wheel(0, random.randint(300, 1200))
        await self.page.wait_for_timeout(random.randint(1000, 3000))
        await self.page.mouse.move(
            random.randint(100, 500),
            random.randint(100, 600),
            steps=10
        )