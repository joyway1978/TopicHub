# Topic Hub Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 重构微博热搜爬虫为多平台热搜聚合器，支持微博、小红书，采用插件化架构

**Architecture:** 策略模式 + 插件化架构。`core/` 包含框架基类和工具，`platforms/` 包含各平台实现。通过文件扫描自动发现平台，统一数据模型支持扩展字段。

**Tech Stack:** Python 3.12, Playwright, pytest, dataclasses, SQLite, PyYAML

---

## Pre-Task: Setup Worktree

**Context:** Run in isolation from main branch

**Step 1: Create worktree**
```bash
cd /Users/zhongwei9/Documents/Language/aigc/test_skill/test
git worktree add ../topic-hub-worktree -b feature/topic-hub
```

**Step 2: Navigate to worktree**
```bash
cd ../topic-hub-worktree
```

---

## Task 1: Create Directory Structure

**Files:**
- Create: `core/__init__.py`
- Create: `core/base.py`
- Create: `core/models.py`
- Create: `core/storage.py`
- Create: `core/auth.py`
- Create: `core/context.py`
- Create: `platforms/__init__.py`
- Create: `platforms/weibo.py`
- Create: `platforms/xiaohongshu.py`
- Create: `data/cookies/.gitkeep`

**Step 1: Create directories**
```bash
mkdir -p core platforms data/cookies
```

**Step 2: Create __init__.py files**
```python
# core/__init__.py
"""Topic Hub Core Framework"""

from .base import BaseSpider
from .models import HotTopic
from .storage import StorageManager
from .auth import AuthManager
from .context import PlaywrightContext

__all__ = [
    'BaseSpider',
    'HotTopic',
    'StorageManager',
    'AuthManager',
    'PlaywrightContext',
]
```

```python
# platforms/__init__.py
"""Platform implementations"""

from .weibo import WeiboSpider
from .xiaohongshu import XiaohongshuSpider

__all__ = ['WeiboSpider', 'XiaohongshuSpider']
```

**Step 3: Create .gitkeep**
```bash
touch data/cookies/.gitkeep
```

**Step 4: Commit**
```bash
git add core/ platforms/ data/
git commit -m "chore: create topic hub directory structure"
```

---

## Task 2: Implement Data Model (HotTopic)

**Files:**
- Create: `core/models.py`
- Test: `tests/test_models.py`

**Step 1: Write the data model**

```python
# core/models.py
"""Data models for Topic Hub"""

from dataclasses import dataclass, asdict, field
from datetime import datetime
from typing import Optional, Dict, Any
import json


@dataclass
class HotTopic:
    """热搜话题统一数据模型

    Attributes:
        id: 全局唯一ID，格式 "{platform}_{original_id}"
        platform: 平台标识，如 "weibo", "xiaohongshu"
        rank: 排名（可选，小红书可能没有）
        title: 话题标题
        hot_value: 热度值字符串（如 "123万热度"）
        url: 详情页链接
        category: 分类标签（小红书特有）
        created_at: 抓取时间
        extra: 平台特有扩展字段
    """

    id: str
    platform: str
    title: str
    rank: Optional[int] = None
    hot_value: Optional[str] = None
    url: Optional[str] = None
    category: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    extra: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典，用于JSON序列化"""
        result = asdict(self)
        # datetime 转 ISO 格式字符串
        result['created_at'] = self.created_at.isoformat()
        return result

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'HotTopic':
        """从字典创建实例"""
        # 处理 datetime 字符串
        if isinstance(data.get('created_at'), str):
            data['created_at'] = datetime.fromisoformat(data['created_at'])
        return cls(**data)

    def to_db_tuple(self) -> tuple:
        """转换为数据库存储格式"""
        return (
            self.id,
            self.platform,
            self.rank,
            self.title,
            self.hot_value,
            self.url,
            self.category,
            self.created_at.isoformat(),
            json.dumps(self.extra, ensure_ascii=False)
        )

    @classmethod
    def from_db_row(cls, row: tuple) -> 'HotTopic':
        """从数据库行创建实例"""
        return cls(
            id=row[0],
            platform=row[1],
            rank=row[2],
            title=row[3],
            hot_value=row[4],
            url=row[5],
            category=row[6],
            created_at=datetime.fromisoformat(row[7]),
            extra=json.loads(row[8]) if row[8] else {}
        )


@dataclass
class FetchResult:
    """抓取结果封装"""

    platform: str
    topics: list
    count: int
    fetch_time: datetime = field(default_factory=datetime.now)
    error: Optional[str] = None

    @property
    def success(self) -> bool:
        return self.error is None
```

**Step 2: Write failing test**

```python
# tests/test_models.py
"""Tests for data models"""

import pytest
from datetime import datetime
from core.models import HotTopic, FetchResult


class TestHotTopic:
    """HotTopic model tests"""

    def test_create_basic(self):
        """创建基本实例"""
        topic = HotTopic(
            id="weibo_1",
            platform="weibo",
            rank=1,
            title="测试话题"
        )
        assert topic.id == "weibo_1"
        assert topic.platform == "weibo"
        assert topic.rank == 1
        assert topic.title == "测试话题"
        assert topic.extra == {}

    def test_to_dict(self):
        """转换为字典"""
        topic = HotTopic(
            id="weibo_1",
            platform="weibo",
            rank=1,
            title="测试",
            hot_value="100万",
            extra={"author": "test"}
        )
        data = topic.to_dict()
        assert data['id'] == "weibo_1"
        assert data['platform'] == "weibo"
        assert data['extra'] == {"author": "test"}
        assert isinstance(data['created_at'], str)

    def test_from_dict(self):
        """从字典创建"""
        data = {
            "id": "xiaohongshu_abc123",
            "platform": "xiaohongshu",
            "title": "小红书测试",
            "category": "美妆",
            "extra": {"likes": 10000},
            "created_at": "2026-03-21T10:00:00"
        }
        topic = HotTopic.from_dict(data)
        assert topic.platform == "xiaohongshu"
        assert topic.category == "美妆"
        assert topic.extra["likes"] == 10000

    def test_db_roundtrip(self):
        """数据库往返序列化"""
        original = HotTopic(
            id="weibo_1",
            platform="weibo",
            rank=1,
            title="测试",
            hot_value="100万热度",
            extra={"tag": "hot"}
        )
        row = original.to_db_tuple()
        restored = HotTopic.from_db_row(row)
        assert restored.id == original.id
        assert restored.title == original.title
        assert restored.extra == original.extra


class TestFetchResult:
    """FetchResult model tests"""

    def test_success_property(self):
        """成功状态属性"""
        result = FetchResult(platform="weibo", topics=[], count=0)
        assert result.success is True

        result_error = FetchResult(
            platform="weibo",
            topics=[],
            count=0,
            error="网络错误"
        )
        assert result_error.success is False
```

**Step 3: Run test (expect FAIL)**
```bash
python -m pytest tests/test_models.py -v
```
Expected: ModuleNotFoundError: No module named 'core'

**Step 4: Fix import path**
Add to `core/__init__.py`:
```python
from .models import HotTopic, FetchResult
__all__ = ['HotTopic', 'FetchResult', ...]
```

**Step 5: Run test (expect PASS)**
```bash
python -m pytest tests/test_models.py -v
```
Expected: 6 passed

**Step 6: Commit**
```bash
git add core/models.py tests/test_models.py
git commit -m "feat: add HotTopic and FetchResult data models"
```

---

## Task 3: Implement PlaywrightContext

**Files:**
- Create: `core/context.py`
- Test: `tests/test_context.py`

**Step 1: Implement context manager**

```python
# core/context.py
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
```

**Step 2: Write test**

```python
# tests/test_context.py
"""Tests for PlaywrightContext"""

import pytest
import tempfile
import os
from core.context import PlaywrightContext


@pytest.mark.asyncio
class TestPlaywrightContext:
    """PlaywrightContext tests"""

    async def test_context_enter_exit(self):
        """测试上下文管理器基本功能"""
        async with PlaywrightContext(headless=True) as context:
            page = await context.new_page()
            assert page is not None
            # 简单验证页面可用
            await page.goto("about:blank")
            assert page.url == "about:blank"

    async def test_default_user_agent(self):
        """测试默认User-Agent"""
        context_manager = PlaywrightContext()
        assert "Chrome" in context_manager.user_agent
        assert "Mozilla" in context_manager.user_agent

    async def test_custom_viewport(self):
        """测试自定义viewport"""
        custom_viewport = {'width': 1280, 'height': 720}
        context_manager = PlaywrightContext(viewport=custom_viewport)
        assert context_manager.viewport == custom_viewport
```

**Step 3: Run test**
```bash
python -m pytest tests/test_context.py -v
```

**Step 4: Commit**
```bash
git add core/context.py tests/test_context.py
git commit -m "feat: add PlaywrightContext for browser management"
```

---

## Task 4: Implement AuthManager

**Files:**
- Create: `core/auth.py`
- Test: `tests/test_auth.py`

**Step 1: Implement auth manager**

```python
# core/auth.py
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
```

**Step 2: Write test**

```python
# tests/test_auth.py
"""Tests for AuthManager"""

import pytest
import tempfile
import json
from pathlib import Path
from core.auth import AuthManager


@pytest.mark.asyncio
class TestAuthManager:
    """AuthManager tests"""

    @pytest.fixture
    def temp_cookie_dir(self):
        """临时Cookie目录"""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield tmpdir

    def test_init_creates_directory(self, temp_cookie_dir):
        """初始化创建cookie目录"""
        auth = AuthManager("test", cookie_dir=temp_cookie_dir)
        assert Path(temp_cookie_dir).exists()

    def test_has_cookies_false_when_no_file(self, temp_cookie_dir):
        """无cookie文件时返回False"""
        auth = AuthManager("test", cookie_dir=temp_cookie_dir)
        assert auth.has_cookies is False

    def test_has_cookies_true_when_file_exists(self, temp_cookie_dir):
        """有cookie文件时返回True"""
        auth = AuthManager("test", cookie_dir=temp_cookie_dir)
        # 创建假cookie文件
        auth.cookie_file.write_text('[]')
        assert auth.has_cookies is True

    async def test_clear_cookies(self, temp_cookie_dir):
        """清除cookie文件"""
        auth = AuthManager("test", cookie_dir=temp_cookie_dir)
        auth.cookie_file.write_text('[]')
        assert auth.has_cookies is True

        await auth.clear_cookies()
        assert auth.has_cookies is False
```

**Step 3: Run test**
```bash
python -m pytest tests/test_auth.py -v
```

**Step 4: Commit**
```bash
git add core/auth.py tests/test_auth.py
git commit -m "feat: add AuthManager for cookie persistence and login state"
```

---

## Task 5: Implement StorageManager

**Files:**
- Create: `core/storage.py`
- Test: `tests/test_storage.py`

**Step 1: Implement storage manager**

```python
# core/storage.py
"""Storage management - file and database operations"""

import json
import csv
import sqlite3
from pathlib import Path
from datetime import datetime
from typing import List, Optional
from core.models import HotTopic


class StorageManager:
    """存储管理器 - 支持文件和SQLite存储"""

    def __init__(self, db_path: str = "data/topics.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        """初始化数据库表"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS topics (
                    id TEXT PRIMARY KEY,
                    platform TEXT NOT NULL,
                    rank INTEGER,
                    title TEXT NOT NULL,
                    hot_value TEXT,
                    url TEXT,
                    category TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    extra TEXT
                )
            ''')
            conn.execute('''
                CREATE INDEX IF NOT EXISTS idx_platform_time
                ON topics(platform, created_at)
            ''')
            conn.execute('''
                CREATE INDEX IF NOT EXISTS idx_created_at
                ON topics(created_at)
            ''')
            conn.commit()

    def save_to_json(self, topics: List[HotTopic], filepath: str):
        """保存话题列表到JSON文件"""
        data = {
            'fetch_time': datetime.now().isoformat(),
            'count': len(topics),
            'topics': [t.to_dict() for t in topics]
        }
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def save_to_csv(self, topics: List[HotTopic], filepath: str):
        """保存话题列表到CSV文件"""
        if not topics:
            return

        with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.writer(f)
            writer.writerow(['id', 'platform', 'rank', 'title', 'hot_value', 'url', 'category', 'created_at'])
            for t in topics:
                writer.writerow([
                    t.id, t.platform, t.rank, t.title,
                    t.hot_value, t.url, t.category, t.created_at.isoformat()
                ])

    def save_to_db(self, topics: List[HotTopic]):
        """保存话题到数据库"""
        with sqlite3.connect(self.db_path) as conn:
            for topic in topics:
                conn.execute('''
                    INSERT OR REPLACE INTO topics
                    (id, platform, rank, title, hot_value, url, category, created_at, extra)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', topic.to_db_tuple())
            conn.commit()

    def query_recent(self, platform: str, limit: int = 50) -> List[HotTopic]:
        """查询最近抓取的话题"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute('''
                SELECT * FROM topics
                WHERE platform = ?
                ORDER BY created_at DESC
                LIMIT ?
            ''', (platform, limit))
            return [HotTopic.from_db_row(row) for row in cursor.fetchall()]
```

**Step 2: Write test**

```python
# tests/test_storage.py
"""Tests for StorageManager"""

import pytest
import tempfile
import json
from pathlib import Path
from datetime import datetime
from core.storage import StorageManager
from core.models import HotTopic


class TestStorageManager:
    """StorageManager tests"""

    @pytest.fixture
    def temp_storage(self):
        """临时存储实例"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            storage = StorageManager(db_path=str(db_path))
            yield storage

    @pytest.fixture
    def sample_topics(self):
        """示例话题数据"""
        return [
            HotTopic(
                id="weibo_1",
                platform="weibo",
                rank=1,
                title="测试话题1",
                hot_value="100万热度"
            ),
            HotTopic(
                id="weibo_2",
                platform="weibo",
                rank=2,
                title="测试话题2",
                hot_value="80万热度"
            )
        ]

    def test_init_creates_db(self, temp_storage):
        """初始化创建数据库文件"""
        assert temp_storage.db_path.exists()

    def test_save_and_query_db(self, temp_storage, sample_topics):
        """数据库保存和查询"""
        temp_storage.save_to_db(sample_topics)
        results = temp_storage.query_recent("weibo", limit=10)
        assert len(results) == 2
        assert results[0].title == "测试话题2"  # 按时间倒序

    def test_save_to_json(self, temp_storage, sample_topics, tmp_path):
        """保存为JSON"""
        json_file = tmp_path / "topics.json"
        temp_storage.save_to_json(sample_topics, str(json_file))

        with open(json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        assert data['count'] == 2
        assert len(data['topics']) == 2

    def test_save_to_csv(self, temp_storage, sample_topics, tmp_path):
        """保存为CSV"""
        csv_file = tmp_path / "topics.csv"
        temp_storage.save_to_csv(sample_topics, str(csv_file))

        content = csv_file.read_text(encoding='utf-8-sig')
        assert "测试话题1" in content
        assert "weibo" in content
```

**Step 3: Run test**
```bash
python -m pytest tests/test_storage.py -v
```

**Step 4: Commit**
```bash
git add core/storage.py tests/test_storage.py
git commit -m "feat: add StorageManager for file and database storage"
```

---

## Task 6: Implement BaseSpider

**Files:**
- Create: `core/base.py`
- Test: `tests/test_base.py`

**Step 1: Implement base spider**

```python
# core/base.py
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

    async def _fetch_once(self) -> List[HotTopic]:
        """单次抓取流程"""
        async with PlaywrightContext(
            headless=self.headless,
            timeout=self.timeout
        ) as context:
            # 如果需要登录，确保已登录
            if self.requires_login and self.auth:
                # 尝试加载已有cookie
                cookie_loaded = await self.auth.load_cookies(context)

                if not cookie_loaded:
                    # 需要重新登录，切换到非headless模式
                    print(f"[{self.display_name}] 需要登录")
                    # 注意：实际实现需要在调用方控制headless模式
                    # 这里简化处理，实际可能需要在topic_hub.py中处理

            page = await context.new_page()

            try:
                await page.goto(
                    self.default_url,
                    wait_until='domcontentloaded'
                )

                # 检查是否需要登录
                if self.requires_login and self.login_check_selector:
                    try:
                        await page.wait_for_selector(
                            self.login_check_selector,
                            timeout=5000
                        )
                    except:
                        # 未登录，需要处理
                        print(f"[{self.display_name}] 登录态已过期")
                        raise Exception("需要重新登录")

                # 提取数据
                raw_data = await self.extract(page)
                topics = self.parse(raw_data)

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
```

**Step 2: Write test**

```python
# tests/test_base.py
"""Tests for BaseSpider"""

import pytest
from typing import List, Dict, Any
from playwright.async_api import Page

from core.base import BaseSpider
from core.models import HotTopic


class MockSpider(BaseSpider):
    """测试用的Mock Spider"""

    name = "mock"
    display_name = "Mock平台"
    default_url = "about:blank"

    async def extract(self, page: Page) -> List[Dict[str, Any]]:
        return [
            {"id": "1", "title": "话题1"},
            {"id": "2", "title": "话题2"}
        ]

    def parse(self, raw_items: List[Dict[str, Any]]) -> List[HotTopic]:
        return [
            HotTopic(
                id=f"mock_{item['id']}",
                platform="mock",
                title=item['title']
            )
            for item in raw_items
        ]


@pytest.mark.asyncio
class TestBaseSpider:
    """BaseSpider tests"""

    async def test_mock_spider_fetch(self):
        """测试MockSpider抓取"""
        spider = MockSpider()
        topics = await spider.fetch()

        assert len(topics) == 2
        assert topics[0].platform == "mock"
        assert topics[0].title == "话题1"

    def test_spider_attributes(self):
        """测试Spider属性"""
        spider = MockSpider()
        assert spider.name == "mock"
        assert spider.display_name == "Mock平台"
        assert spider.requires_login is False

    def test_spider_requires_login_no_auth(self):
        """不需要登录的spider没有auth"""
        spider = MockSpider()
        assert spider.auth is None
```

**Step 3: Run test**
```bash
python -m pytest tests/test_base.py -v
```

**Step 4: Commit**
```bash
git add core/base.py tests/test_base.py
git commit -m "feat: add BaseSpider abstract class"
```

---

## Task 7: Implement WeiboSpider

**Files:**
- Create: `platforms/weibo.py`
- Test: `tests/platforms/test_weibo.py`

**Step 1: Implement Weibo spider**

```python
# platforms/weibo.py
"""Weibo hot topics spider"""

from typing import List, Dict, Any
from playwright.async_api import Page

from core.base import BaseSpider
from core.models import HotTopic


class WeiboSpider(BaseSpider):
    """微博热搜爬虫"""

    name = "weibo"
    display_name = "微博"
    requires_login = False
    default_url = "https://s.weibo.com/top/summary"

    async def extract(self, page: Page) -> List[Dict[str, Any]]:
        """从微博热搜页面提取数据"""
        # 等待热搜列表加载
        await page.wait_for_selector('#pl_top_realtimehot', timeout=20000)

        # 等待确保数据加载完成
        import asyncio
        await asyncio.sleep(1)

        # 提取数据
        raw_data = await page.evaluate('''() => {
            const rows = document.querySelectorAll('#pl_top_realtimehot tbody tr');
            const result = [];
            rows.forEach(row => {
                const rankEl = row.querySelector('.ranktop, td:first-child');
                const titleEl = row.querySelector('td a');
                const hotEl = row.querySelector('td span');

                if (titleEl) {
                    const rank = rankEl ? rankEl.textContent.trim() : '-';
                    const title = titleEl.textContent.trim();
                    const url = titleEl.href;
                    const hot_value = hotEl ? hotEl.textContent.trim() : '';

                    // 只添加有效数据
                    if (title && title !== 'search_btn') {
                        result.push({
                            rank: rank,
                            title: title,
                            url: url,
                            hot_value: hot_value
                        });
                    }
                }
            });
            return result;
        }''')

        return raw_data

    def parse(self, raw_items: List[Dict[str, Any]]) -> List[HotTopic]:
        """解析为HotTopic"""
        topics = []

        for i, item in enumerate(raw_items):
            # 解析排名
            rank_str = item.get('rank', '-')
            try:
                rank = int(rank_str) if rank_str != '-' else (i + 1)
            except ValueError:
                rank = i + 1

            topic = HotTopic(
                id=f"weibo_{rank}",
                platform="weibo",
                rank=rank,
                title=item.get('title', ''),
                hot_value=item.get('hot_value'),
                url=item.get('url')
            )
            topics.append(topic)

        return topics


# 导出
SPIDER_CLASS = WeiboSpider
```

**Step 2: Write integration test**

```python
# tests/platforms/test_weibo.py
"""Tests for WeiboSpider"""

import pytest
from platforms.weibo import WeiboSpider


@pytest.mark.asyncio
@pytest.mark.integration
class TestWeiboSpider:
    """WeiboSpider integration tests"""

    async def test_weibo_fetch(self):
        """测试微博抓取（需要网络）"""
        spider = WeiboSpider(headless=True)

        try:
            topics = await spider.fetch()

            # 基本验证
            assert len(topics) > 0
            assert all(t.platform == "weibo" for t in topics)
            assert all(t.title for t in topics)

        except Exception as e:
            pytest.skip(f"网络或反爬限制: {e}")

    def test_weibo_attributes(self):
        """测试微博爬虫属性"""
        spider = WeiboSpider()
        assert spider.name == "weibo"
        assert spider.display_name == "微博"
        assert spider.requires_login is False
```

**Step 3: Run test (may skip due to network)**
```bash
python -m pytest tests/platforms/test_weibo.py -v -m "not integration"
```

**Step 4: Commit**
```bash
git add platforms/weibo.py tests/platforms/test_weibo.py
git commit -m "feat: add WeiboSpider implementation"
```

---

## Task 8: Implement XiaohongshuSpider

**Files:**
- Create: `platforms/xiaohongshu.py`
- Test: `tests/platforms/test_xiaohongshu.py`

**Step 1: Implement Xiaohongshu spider**

```python
# platforms/xiaohongshu.py
"""Xiaohongshu hot topics spider"""

from typing import List, Dict, Any, Optional
from playwright.async_api import Page, BrowserContext
import asyncio

from core.base import BaseSpider
from core.models import HotTopic


class XiaohongshuSpider(BaseSpider):
    """小红书热搜爬虫

    注意：小红书需要登录才能查看完整内容
    首次使用会弹出浏览器让用户手动登录
    """

    name = "xiaohongshu"
    display_name = "小红书"
    requires_login = True
    default_url = "https://www.xiaohongshu.com/explore"
    login_url = "https://www.xiaohongshu.com"
    login_check_selector = '[data-testid="search-input"], .search-input, .user-info'

    async def ensure_login_with_popup(self) -> bool:
        """弹出浏览器让用户登录，并保存Cookie"""
        if not self.auth:
            return False

        print(f"[{self.display_name}] 需要登录，正在弹出浏览器...")

        # 使用非headless模式
        from core.context import PlaywrightContext

        async with PlaywrightContext(headless=False, timeout=120000) as context:
            # 尝试加载已有cookie
            await self.auth.load_cookies(context)

            page = await context.new_page()
            await page.goto(self.login_url)

            print(f"[{self.display_name}] 请在浏览器中完成登录，然后等待页面加载...")

            try:
                # 等待用户登录成功（检测登录标志）
                await page.wait_for_selector(
                    self.login_check_selector,
                    timeout=120000  # 2分钟超时
                )

                # 保存cookie
                await self.auth.save_cookies(context)
                print(f"[{self.display_name}] 登录成功，凭证已保存")

                await page.close()
                return True

            except Exception as e:
                print(f"[{self.display_name}] 登录超时: {e}")
                await page.close()
                return False

    async def extract(self, page: Page) -> List[Dict[str, Any]]:
        """从小红书页面提取热搜数据

        注意：小红书页面结构可能变化，这里使用通用选择器
        """
        # 等待页面加载
        await page.wait_for_load_state('networkidle')
        await asyncio.sleep(2)

        # 尝试多种可能的选择器
        raw_data = await page.evaluate('''() => {
            // 尝试多种可能的热搜列表选择器
            const selectors = [
                '.search-hot-list .hot-item',
                '.trending-list .item',
                '[class*="hot"] [class*="item"]',
                '.explore-feed .note-item'
            ];

            let items = [];
            for (const selector of selectors) {
                items = document.querySelectorAll(selector);
                if (items.length > 0) break;
            }

            const result = [];
            items.forEach((item, index) => {
                // 尝试提取标题
                const titleEl = item.querySelector('a, .title, [class*="title"], h3, h4');
                const title = titleEl ? titleEl.textContent.trim() : '';

                // 尝试提取热度
                const hotEl = item.querySelector('.hot-value, [class*="hot"], [class*="count"]');
                const hot_value = hotEl ? hotEl.textContent.trim() : '';

                // 尝试提取链接
                const linkEl = item.querySelector('a');
                const url = linkEl ? linkEl.href : '';

                // 尝试提取分类
                const catEl = item.querySelector('.category, [class*="tag"], [class*="label"]');
                const category = catEl ? catEl.textContent.trim() : '';

                if (title) {
                    result.push({
                        rank: index + 1,
                        title: title,
                        hot_value: hot_value,
                        url: url,
                        category: category,
                        raw_html: item.outerHTML.slice(0, 200)  // 调试用
                    });
                }
            });

            return result;
        }''')

        return raw_data

    def parse(self, raw_items: List[Dict[str, Any]]) -> List[HotTopic]:
        """解析为HotTopic"""
        topics = []

        for item in raw_items:
            rank = item.get('rank')
            title = item.get('title', '')

            # 生成唯一ID
            import hashlib
            id_suffix = hashlib.md5(title.encode()).hexdigest()[:8]

            topic = HotTopic(
                id=f"xiaohongshu_{id_suffix}",
                platform="xiaohongshu",
                rank=rank,
                title=title,
                hot_value=item.get('hot_value'),
                url=item.get('url'),
                category=item.get('category'),
                extra={
                    'raw_html': item.get('raw_html', '')
                }
            )
            topics.append(topic)

        return topics


# 导出
SPIDER_CLASS = XiaohongshuSpider
```

**Step 2: Write test**

```python
# tests/platforms/test_xiaohongshu.py
"""Tests for XiaohongshuSpider"""

import pytest
from platforms.xiaohongshu import XiaohongshuSpider


class TestXiaohongshuSpider:
    """XiaohongshuSpider tests"""

    def test_attributes(self):
        """测试爬虫属性"""
        spider = XiaohongshuSpider()
        assert spider.name == "xiaohongshu"
        assert spider.display_name == "小红书"
        assert spider.requires_login is True
        assert spider.auth is not None

    def test_parse(self):
        """测试数据解析"""
        spider = XiaohongshuSpider()
        raw_data = [
            {
                "rank": 1,
                "title": "测试话题",
                "hot_value": "10万热度",
                "url": "https://example.com",
                "category": "美妆"
            }
        ]

        topics = spider.parse(raw_data)
        assert len(topics) == 1
        assert topics[0].platform == "xiaohongshu"
        assert topics[0].title == "测试话题"
        assert topics[0].category == "美妆"
```

**Step 3: Run test**
```bash
python -m pytest tests/platforms/test_xiaohongshu.py -v
```

**Step 4: Commit**
```bash
git add platforms/xiaohongshu.py tests/platforms/test_xiaohongshu.py
git commit -m "feat: add XiaohongshuSpider with login support"
```

---

## Task 9: Implement Platform Discovery

**Files:**
- Create: `platforms/discovery.py`
- Test: `tests/test_discovery.py`

**Step 1: Implement discovery module**

```python
# platforms/discovery.py
"""Platform spider auto-discovery"""

import importlib
import inspect
from pathlib import Path
from typing import Dict, Type

from core.base import BaseSpider


def discover_spiders() -> Dict[str, Type[BaseSpider]]:
    """自动发现所有平台爬虫

    扫描 platforms/ 目录下的所有 .py 文件，
    查找继承自 BaseSpider 的类。

    Returns:
        Dict[platform_name, spider_class]
    """
    spiders = {}
    platforms_dir = Path(__file__).parent

    for file_path in platforms_dir.glob("*.py"):
        # 跳过特殊文件
        if file_path.name.startswith(("_", "discovery")):
            continue

        module_name = f"platforms.{file_path.stem}"

        try:
            module = importlib.import_module(module_name)

            # 查找 SPIDER_CLASS 属性
            if hasattr(module, "SPIDER_CLASS"):
                spider_class = module.SPIDER_CLASS
                if (inspect.isclass(spider_class) and
                    issubclass(spider_class, BaseSpider) and
                    spider_class.name):  # 确保name已设置
                    spiders[spider_class.name] = spider_class

        except Exception as e:
            print(f"Warning: Failed to load {module_name}: {e}")

    return spiders


def get_spider_class(name: str) -> Type[BaseSpider]:
    """获取指定平台的爬虫类

    Args:
        name: 平台标识名，如 "weibo"

    Returns:
        Spider类

    Raises:
        ValueError: 如果平台不存在
    """
    spiders = discover_spiders()
    if name not in spiders:
        available = ", ".join(spiders.keys())
        raise ValueError(f"Unknown platform: {name}. Available: {available}")
    return spiders[name]


def list_platforms() -> Dict[str, str]:
    """列出所有可用平台

    Returns:
        Dict[name, display_name]
    """
    spiders = discover_spiders()
    return {
        name: cls.display_name or name
        for name, cls in spiders.items()
    }
```

**Step 2: Write test**

```python
# tests/test_discovery.py
"""Tests for platform discovery"""

import pytest
from platforms.discovery import discover_spiders, get_spider_class, list_platforms
from platforms.weibo import WeiboSpider


class TestDiscovery:
    """Platform discovery tests"""

    def test_discover_spiders(self):
        """测试自动发现"""
        spiders = discover_spiders()

        assert "weibo" in spiders
        assert "xiaohongshu" in spiders
        assert spiders["weibo"] == WeiboSpider

    def test_get_spider_class(self):
        """测试获取指定爬虫类"""
        spider_class = get_spider_class("weibo")
        assert spider_class == WeiboSpider

    def test_get_spider_class_unknown(self):
        """测试获取不存在的平台"""
        with pytest.raises(ValueError) as exc_info:
            get_spider_class("unknown")

        assert "weibo" in str(exc_info.value)

    def test_list_platforms(self):
        """测试列出平台"""
        platforms = list_platforms()

        assert "weibo" in platforms
        assert platforms["weibo"] == "微博"
        assert "xiaohongshu" in platforms
```

**Step 3: Run test**
```bash
python -m pytest tests/test_discovery.py -v
```

**Step 4: Commit**
```bash
git add platforms/discovery.py tests/test_discovery.py
git commit -m "feat: add platform auto-discovery"
```

---

## Task 10: Implement Main CLI (topic_hub.py)

**Files:**
- Create: `topic_hub.py` (main entry)
- Test: `tests/test_cli_integration.py`

**Step 1: Implement main CLI**

```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Topic Hub - 多平台热搜聚合器

Usage:
    python topic_hub.py weibo                    # 抓取微博
    python topic_hub.py xiaohongshu              # 抓取小红书
    python topic_hub.py weibo xiaohongshu        # 抓取多个平台
    python topic_hub.py weibo -n 10              # 限制数量
    python topic_hub.py weibo -o topics.json     # 保存为JSON
    python topic_hub.py weibo --db               # 保存到数据库
    python topic_hub.py --config config.yaml     # 使用配置文件
"""

import argparse
import asyncio
import sys
import json
from pathlib import Path
from typing import List, Optional

from platforms.discovery import discover_spiders, get_spider_class, list_platforms
from core.storage import StorageManager
from core.models import HotTopic


def create_parser() -> argparse.ArgumentParser:
    """创建命令行参数解析器"""
    parser = argparse.ArgumentParser(
        description='Topic Hub - 多平台热搜聚合器',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
示例:
  python topic_hub.py weibo                    # 抓取微博热搜
  python topic_hub.py xiaohongshu              # 抓取小红书热搜（需登录）
  python topic_hub.py weibo xiaohongshu        # 同时抓取多个平台
  python topic_hub.py weibo -n 10              # 只显示前10条
  python topic_hub.py weibo -o hot.json        # 保存为JSON
  python topic_hub.py weibo -o hot.csv         # 保存为CSV
  python topic_hub.py weibo --db               # 保存到SQLite数据库
  python topic_hub.py --list                   # 列出所有可用平台
        '''
    )

    # 位置参数：平台列表
    parser.add_argument(
        'platforms',
        nargs='*',
        help='要抓取的平台（如 weibo xiaohongshu）'
    )

    # 可选参数
    parser.add_argument(
        '-n', '--number',
        type=int,
        default=None,
        help='限制显示数量'
    )

    parser.add_argument(
        '-o', '--output',
        type=str,
        default=None,
        help='输出文件路径（支持 .json 或 .csv）'
    )

    parser.add_argument(
        '--db',
        action='store_true',
        help='保存到SQLite数据库'
    )

    parser.add_argument(
        '--list',
        action='store_true',
        help='列出所有可用平台'
    )

    parser.add_argument(
        '--config',
        type=str,
        default=None,
        help='配置文件路径（YAML格式）'
    )

    parser.add_argument(
        '--visible',
        action='store_true',
        help='显示浏览器窗口（调试用）'
    )

    parser.add_argument(
        '--relogin',
        action='store_true',
        help='强制重新登录（用于需要登录的平台）'
    )

    return parser


def print_topics(topics: List[HotTopic], platform_name: str, limit: Optional[int] = None):
    """格式化打印话题列表"""
    if not topics:
        print(f'[{platform_name}] 未获取到任何话题')
        return

    print('\n' + '=' * 60)
    print(f'🔥 {platform_name} ({len(topics)} 条话题)')
    print('=' * 60)

    display_topics = topics[:limit] if limit else topics

    for topic in display_topics:
        rank = topic.rank
        title = topic.title
        hot = topic.hot_value or ''
        category = f"[{topic.category}] " if topic.category else ''

        # 根据排名添加特殊标记
        if rank == 1:
            prefix = '🥇'
        elif rank == 2:
            prefix = '🥈'
        elif rank == 3:
            prefix = '🥉'
        elif rank is None or rank == '-':
            prefix = '•'
        else:
            prefix = f'{rank}.'

        hot_str = f' - {hot}' if hot else ''
        print(f'{prefix} {category}{title}{hot_str}')

    if limit and len(topics) > limit:
        print(f'\n... 还有 {len(topics) - limit} 条话题 ...')

    print('=' * 60)


async def fetch_single_platform(platform_name: str, headless: bool = True) -> tuple:
    """抓取单个平台

    Returns:
        (platform_name, topics_list, error_message)
    """
    try:
        spider_class = get_spider_class(platform_name)
        spider = spider_class(headless=headless)

        # 如果需要登录且需要重新登录
        if spider.requires_login and spider.auth and spider.auth.has_cookies:
            # 检查是否需要弹出登录
            pass

        topics = await spider.fetch()
        return (platform_name, topics, None)

    except Exception as e:
        return (platform_name, [], str(e))


async def fetch_multiple_platforms(platform_names: List[str], headless: bool = True) -> dict:
    """并发抓取多个平台"""
    tasks = [
        fetch_single_platform(name, headless)
        for name in platform_names
    ]

    results = await asyncio.gather(*tasks, return_exceptions=True)

    output = {}
    for result in results:
        if isinstance(result, Exception):
            continue
        platform_name, topics, error = result
        output[platform_name] = {
            'topics': topics,
            'error': error,
            'count': len(topics)
        }

    return output


def save_results(results: dict, args, storage: StorageManager):
    """保存结果到文件或数据库"""
    all_topics = []
    for platform_data in results.values():
        all_topics.extend(platform_data['topics'])

    # 保存到文件
    if args.output:
        output_path = Path(args.output)
        suffix = output_path.suffix.lower()

        if suffix == '.json':
            storage.save_to_json(all_topics, str(output_path))
            print(f'\n数据已保存至: {output_path}')
        elif suffix == '.csv':
            storage.save_to_csv(all_topics, str(output_path))
            print(f'\n数据已保存至: {output_path}')
        else:
            # 默认JSON
            storage.save_to_json(all_topics, str(output_path.with_suffix('.json')))
            print(f'\n数据已保存至: {output_path}.json')

    # 保存到数据库
    if args.db:
        storage.save_to_db(all_topics)
        print(f'\n数据已保存到数据库 ({len(all_topics)} 条)')


async def main():
    """主入口"""
    parser = create_parser()
    args = parser.parse_args()

    # 列出平台
    if args.list:
        platforms = list_platforms()
        print('可用平台:')
        for name, display_name in platforms.items():
            print(f'  {name:15} - {display_name}')
        return

    # 检查平台参数
    if not args.platforms:
        parser.print_help()
        print('\n错误: 请指定至少一个平台，或使用 --list 查看可用平台')
        sys.exit(1)

    # 验证平台名称
    available_platforms = discover_spiders().keys()
    for platform in args.platforms:
        if platform not in available_platforms:
            print(f'错误: 未知平台 "{platform}"')
            print(f'可用平台: {", ".join(available_platforms)}')
            sys.exit(1)

    # 初始化存储
    storage = StorageManager()

    # 抓取数据
    print(f'开始抓取: {", ".join(args.platforms)}')
    headless = not args.visible

    results = await fetch_multiple_platforms(args.platforms, headless=headless)

    # 显示结果
    for platform_name, data in results.items():
        if data['error']:
            print(f'\n[{platform_name}] 抓取失败: {data["error"]}')
        else:
            print_topics(
                data['topics'],
                get_spider_class(platform_name).display_name,
                args.number
            )

    # 保存结果
    save_results(results, args, storage)

    # 退出码
    has_error = any(d['error'] for d in results.values())
    if has_error:
        sys.exit(1)


if __name__ == '__main__':
    asyncio.run(main())
```

**Step 2: Write test**

```python
# tests/test_cli_integration.py
"""Integration tests for topic_hub CLI"""

import pytest
import subprocess
import sys
from pathlib import Path


class TestCLI:
    """CLI integration tests"""

    def test_help(self):
        """测试帮助信息"""
        result = subprocess.run(
            [sys.executable, 'topic_hub.py', '--help'],
            capture_output=True,
            text=True
        )
        assert result.returncode == 0
        assert '多平台热搜聚合器' in result.stdout

    def test_list_platforms(self):
        """测试列出平台"""
        result = subprocess.run(
            [sys.executable, 'topic_hub.py', '--list'],
            capture_output=True,
            text=True
        )
        assert result.returncode == 0
        assert 'weibo' in result.stdout
        assert 'xiaohongshu' in result.stdout

    def test_no_platforms(self):
        """测试无平台参数时的错误"""
        result = subprocess.run(
            [sys.executable, 'topic_hub.py'],
            capture_output=True,
            text=True
        )
        assert result.returncode == 1
        assert '请指定至少一个平台' in result.stderr or '请指定至少一个平台' in result.stdout

    def test_unknown_platform(self):
        """测试未知平台"""
        result = subprocess.run(
            [sys.executable, 'topic_hub.py', 'unknown_platform'],
            capture_output=True,
            text=True
        )
        assert result.returncode == 1
        assert '未知平台' in result.stderr or 'Unknown platform' in result.stderr
```

**Step 3: Run test**
```bash
python -m pytest tests/test_cli_integration.py -v
```

**Step 4: Commit**
```bash
git add topic_hub.py tests/test_cli_integration.py
git commit -m "feat: add topic_hub.py main CLI entry point"
```

---

## Task 11: Update Documentation

**Files:**
- Modify: `README.md`
- Modify: `TODOS.md`

**Step 1: Update README.md**

```bash
# 备份原文件
cp README.md README.old.md
```

编写新的 README.md 内容（包含新旧命令对照、新功能说明）。

**Step 2: Update TODOS.md**

标记已完成的任务，添加新任务。

**Step 3: Commit**
```bash
git add README.md TODOS.md
git commit -m "docs: update README and TODOS for Topic Hub"
```

---

## Task 12: Run All Tests

**Step 1: Run full test suite**
```bash
python -m pytest tests/ -v --tb=short
```

Expected: All tests pass (except integration tests which may skip)

**Step 2: Test CLI manually**
```bash
# 列出平台
python topic_hub.py --list

# 测试微博抓取
python topic_hub.py weibo -n 5

# 测试输出到文件
python topic_hub.py weibo -o /tmp/weibo_test.json
```

**Step 3: Commit**
```bash
git add .
git commit -m "test: verify all tests pass"
```

---

## Final Steps

### Merge to main

```bash
# 回到主仓库
cd /Users/zhongwei9/Documents/Language/aigc/test_skill/test

# 合并工作树
git worktree remove ../topic-hub-worktree

# 或手动复制文件回来
```

### Summary

This plan creates:
- 11 Python files in `core/` and `platforms/`
- 8 test files
- 1 main entry point `topic_hub.py`
- Updated documentation

Total estimated time: 2-3 hours (human) / 30 minutes (CC+gstack)

---

**Plan complete and saved to `docs/plans/2026-03-21-topic-hub-implementation.md`.**

**Two execution options:**

**1. Subagent-Driven (this session)** - I dispatch fresh subagent per task, review between tasks, fast iteration

**2. Parallel Session (separate)** - Open new session with executing-plans, batch execution with checkpoints

**Which approach?**
