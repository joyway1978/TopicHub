"""Authentication and cookie management"""

import json
import os
from pathlib import Path
from typing import Optional
from playwright.async_api import BrowserContext, Page


class AuthManager:
    """认证管理器 - 处理登录态和Cookie持久化

    特性:
    - Cookie 自动保存和加载
    - 登录态自动检测
    - 过期自动重新登录
    """

    def __init__(self, platform: str, cookie_dir: str = "data/cookies"):
        self.platform = platform
        self.cookie_dir = Path(cookie_dir)
        self.cookie_dir.mkdir(parents=True, exist_ok=True)
        self.cookie_file = self.cookie_dir / f"{platform}.json"

    @property
    def has_cookies(self) -> bool:
        """检查是否存在已保存的Cookie"""
        return self.cookie_file.exists()

    async def load_cookies(self, context: BrowserContext) -> bool:
        """加载已保存的Cookie到上下文"""
        if not self.has_cookies:
            return False

        try:
            with open(self.cookie_file, 'r', encoding='utf-8') as f:
                cookies = json.load(f)
            await context.add_cookies(cookies)
            return True
        except (json.JSONDecodeError, IOError):
            return False

    async def save_cookies(self, context: BrowserContext):
        """从上下文保存Cookie到文件"""
        cookies = await context.cookies()
        with open(self.cookie_file, 'w', encoding='utf-8') as f:
            json.dump(cookies, f, indent=2, ensure_ascii=False)

    async def clear_cookies(self):
        """清除保存的Cookie"""
        if self.cookie_file.exists():
            self.cookie_file.unlink()

    async def is_logged_in(self, page: Page, check_selector: str) -> bool:
        """检查是否已登录

        Args:
            page: 当前页面
            check_selector: 登录后才存在的元素选择器
        """
        try:
            await page.wait_for_selector(check_selector, timeout=5000)
            return True
        except:
            return False

    async def ensure_login(
        self,
        context: BrowserContext,
        login_url: str,
        check_selector: str,
        timeout: int = 120000
    ) -> bool:
        """确保已登录，如果需要则弹出浏览器让用户登录

        Args:
            context: 浏览器上下文
            login_url: 登录页面URL
            check_selector: 登录成功标志元素
            timeout: 登录等待超时（毫秒）

        Returns:
            bool: 是否登录成功
        """
        # 1. 尝试加载已有Cookie
        if await self.load_cookies(context):
            page = await context.new_page()
            await page.goto(login_url)

            # 2. 验证Cookie是否有效
            if await self.is_logged_in(page, check_selector):
                print(f"[{self.platform}] 使用已保存的登录状态")
                await page.close()
                return True

            # Cookie 无效，关闭页面
            await page.close()
            print(f"[{self.platform}] 登录状态已过期，需要重新登录")
            await self.clear_cookies()

        # 3. 需要重新登录
        print(f"[{self.platform}] 请在弹出的浏览器中完成登录...")

        # 注意：实际登录需要非headless模式，这里由调用方控制
        return False  # 返回False表示需要调用方处理登录流程
