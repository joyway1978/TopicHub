"""Base spider class and utilities"""

from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
import asyncio
import sys
from playwright.async_api import Page, BrowserContext

from core.models import HotTopic
from core.context import PlaywrightContext
from core.auth import AuthManager


class BaseSpider(ABC):
    """爬虫抽象基类 - 所有平台必须继承实现

    子类必须实现:
    - name: 平台标识符
    - display_name: 显示名称
    - extract(): 从页面提取原始数据
    - parse(): 解析为HotTopic列表

    可选重写:
    - requires_login: 是否需要登录
    - login_url: 登录页面URL
    - login_check_selector: 登录检测选择器
    - login(): 自定义登录逻辑
    """

    # 类属性 - 子类必须定义
    name: str = ""  # 平台标识，如 "weibo"
    display_name: str = ""  # 显示名称，如 "微博"

    # 类属性 - 可选重写
    requires_login: bool = False
    login_url: Optional[str] = None
    login_check_selector: Optional[str] = None
    default_url: Optional[str] = None

    def __init__(
        self,
        headless: bool = True,
        timeout: int = 60000,
        max_retries: int = 1
    ):
        self.headless = headless
        self.timeout = timeout
        self.max_retries = max_retries

        # 如果需要登录，初始化认证管理器
        self.auth: Optional[AuthManager] = None
        if self.requires_login:
            self.auth = AuthManager(self.name)

    @abstractmethod
    async def extract(self, page: Page) -> List[Dict[str, Any]]:
        """从页面提取原始数据

        Args:
            page: Playwright Page对象

        Returns:
            原始数据列表，每个元素是一个字典
        """
        pass

    @abstractmethod
    def parse(self, raw_items: List[Dict[str, Any]]) -> List[HotTopic]:
        """解析原始数据为统一数据模型

        Args:
            raw_items: extract() 返回的原始数据

        Returns:
            HotTopic 对象列表
        """
        pass

    async def login(self, context: BrowserContext) -> bool:
        """处理登录（需要登录的平台可重写）

        默认实现使用 AuthManager 的自动登录流程。
        如果需要自定义登录逻辑（如扫码、短信验证），子类可以重写此方法。

        Returns:
            bool: 是否登录成功
        """
        if not self.requires_login or not self.auth:
            return True

        if not self.login_url or not self.login_check_selector:
            raise ValueError(f"{self.name} 需要设置 login_url 和 login_check_selector")

        # 使用非headless模式弹出浏览器让用户登录
        page = await context.new_page()
        await page.goto(self.login_url)

        print(f"[{self.display_name}] 请在浏览器中完成登录...")

        # 等待用户登录成功
        try:
            await page.wait_for_selector(
                self.login_check_selector,
                timeout=120000  # 2分钟超时
            )
            # 登录成功，保存cookie
            await self.auth.save_cookies(context)
            print(f"[{self.display_name}] 登录成功，已保存凭证")
            await page.close()
            return True
        except Exception as e:
            print(f"[{self.display_name}] 登录超时或失败: {e}")
            await page.close()
            return False

    async def _ensure_logged_in(self, context: BrowserContext) -> bool:
        """确保已登录，如果需要则执行登录流程

        Returns:
            bool: 是否已登录（或登录成功）
        """
        if not self.requires_login or not self.auth:
            return True

        # 尝试加载已有cookie
        cookie_loaded = await self.auth.load_cookies(context)

        if not cookie_loaded:
            # 没有cookie，需要登录
            if self.headless:
                raise Exception(
                    f"{self.display_name} 需要登录。"
                    f"请使用 --visible 参数运行以弹出浏览器进行登录："
                    f"python topic_hub.py {self.name} --visible"
                )
            print(f"[{self.display_name}] 需要登录，请在弹出的浏览器窗口中完成登录...")
            return await self.login(context)

        # 有cookie，验证是否有效
        page = await context.new_page()
        try:
            await page.goto(self.default_url, wait_until='domcontentloaded')

            if self.login_check_selector:
                try:
                    await page.wait_for_selector(
                        self.login_check_selector,
                        timeout=5000
                    )
                    print(f"[{self.display_name}] 使用已保存的登录状态")
                    await page.close()
                    return True
                except:
                    # cookie已过期
                    await page.close()
                    await self.auth.clear_cookies()  # 清除无效cookie
                    print(f"[{self.display_name}] 登录状态已过期，需要重新登录")
                    if self.headless:
                        raise Exception(
                            f"{self.display_name} 登录状态已过期。"
                            f"请使用 --visible 参数重新登录："
                            f"python topic_hub.py {self.name} --visible"
                        )
                    return await self.login(context)
            return True
        except Exception as e:
            await page.close()
            raise e

    async def _fetch_once(self) -> List[HotTopic]:
        """单次抓取流程"""
        async with PlaywrightContext(
            headless=self.headless,
            timeout=self.timeout
        ) as context:
            # 确保已登录（如果需要）
            if self.requires_login and self.auth:
                logged_in = await self._ensure_logged_in(context)
                if not logged_in:
                    raise Exception(f"{self.display_name} 登录失败")

            # 创建页面并提取数据
            print(f"[{self.display_name}] 正在打开页面提取数据...")
            page = await context.new_page()
            try:
                print(f"[{self.display_name}] 访问 {self.default_url}...")
                await page.goto(
                    self.default_url,
                    wait_until='domcontentloaded'
                )
                print(f"[{self.display_name}] 页面加载完成，开始提取...")

                raw_data = await self.extract(page)
                print(f"[{self.display_name}] 提取完成，解析数据...")
                topics = self.parse(raw_data)
                print(f"[{self.display_name}] 完成，共 {len(topics)} 条数据")
                return topics
            finally:
                await page.close()

    async def fetch(self) -> List[HotTopic]:
        """抓取数据（带重试）

        Returns:
            HotTopic 列表

        Raises:
            Exception: 所有重试失败后抛出最后一次错误
        """
        last_error = None

        for attempt in range(self.max_retries + 1):
            try:
                return await self._fetch_once()
            except Exception as e:
                last_error = e
                if attempt < self.max_retries:
                    print(f'[{self.display_name}] 第 {attempt + 1} 次尝试失败，1秒后重试...', file=sys.stderr)
                    await asyncio.sleep(1)
                else:
                    break

        raise last_error
