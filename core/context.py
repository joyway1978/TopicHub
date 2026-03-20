"""Playwright browser context management"""

from playwright.async_api import async_playwright, BrowserContext
from typing import Optional


class PlaywrightContext:
    """Playwright 浏览器上下文管理器

    使用示例:
        async with PlaywrightContext(headless=True) as context:
            page = await context.new_page()
            await page.goto("https://example.com")
    """

    DEFAULT_USER_AGENT = (
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) '
        'AppleWebKit/537.36 (KHTML, like Gecko) '
        'Chrome/120.0.0.0 Safari/537.36'
    )

    def __init__(
        self,
        headless: bool = True,
        timeout: int = 60000,
        user_agent: Optional[str] = None,
        viewport: Optional[dict] = None
    ):
        self.headless = headless
        self.timeout = timeout
        self.user_agent = user_agent or self.DEFAULT_USER_AGENT
        self.viewport = viewport or {'width': 1920, 'height': 1080}

        self._playwright = None
        self._browser = None
        self._context = None

    async def __aenter__(self) -> BrowserContext:
        """异步上下文管理器入口"""
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(
            headless=self.headless
        )
        self._context = await self._browser.new_context(
            viewport=self.viewport,
            user_agent=self.user_agent
        )
        # 设置默认超时
        self._context.set_default_timeout(self.timeout)
        return self._context

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器退出"""
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()
        # 不吞噬异常
        return False

    async def load_cookies(self, cookie_file: str):
        """从文件加载 cookies"""
        import json
        try:
            with open(cookie_file, 'r') as f:
                cookies = json.load(f)
            await self._context.add_cookies(cookies)
            return True
        except FileNotFoundError:
            return False

    async def save_cookies(self, cookie_file: str):
        """保存 cookies 到文件"""
        import json
        cookies = await self._context.cookies()
        with open(cookie_file, 'w') as f:
            json.dump(cookies, f, indent=2)
