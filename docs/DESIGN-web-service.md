# Topic Hub Web Service 设计方案

## 概述

将 Topic Hub 从纯命令行工具扩展为**CLI + Web 双模式**服务，提供：
- 保留并增强原有的命令行功能
- 新增的 RESTful API 服务（FastAPI + SQLAlchemy）
- 现代化 Web 界面（Next.js + TypeScript + Tailwind）
- 定时自动抓取和实时数据展示

**核心设计原则**：
- CLI 和 Web 共用同一套核心代码（models, spiders, storage）
- SQLite 单文件数据库，部署简单，零配置
- 本地文件缓存和队列，无需 Redis
- 渐进式升级：现有用户可无感切换到新版本

---

## 技术栈

### Backend
- **FastAPI**: 高性能异步 Web 框架
- **SQLAlchemy 2.0**: ORM 数据库操作（支持 SQLite）
- **APScheduler**: 轻量级定时任务（进程内调度）
- **Pydantic**: 数据验证
- **SQLite**: 单文件数据库，无需额外服务
- **本地文件缓存**: diskcache 或自研 JSON 文件缓存
- **本地文件队列**: SQLite 队列或自研 JSON 文件队列
- **uv**: Python 包管理和项目工具（替代 pip）

### Frontend
- **Next.js 14**: React 全栈框架（App Router）
- **TypeScript**: 类型安全
- **Tailwind CSS**: 原子化 CSS
- **shadcn/ui**: 组件库
- **TanStack Query**: 数据获取和缓存

---

## 架构设计

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        Topic Hub (CLI + Web 双模式)                          │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                      Core Layer (共用核心)                            │   │
│  │  ┌─────────────────────────────────────────────────────────────┐    │   │
│  │  │  Models: HotTopic, Platform (SQLAlchemy 兼容 Pydantic)       │    │   │
│  │  │  Spiders: BaseSpider, WeiboSpider, BaiduSpider...           │    │   │
│  │  │  Storage: SQLiteStorage (JSON/CSV 保留)                     │    │   │
│  │  │  BrowserPool: Playwright 连接池 (限流控制)                   │    │   │
│  │  └─────────────────────────────────────────────────────────────┘    │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
│  ┌─────────────────────────────┐    ┌─────────────────────────────────────┐ │
│  │      CLI Mode (保留)         │    │         Web Mode (新增)              │ │
│  │  ┌───────────────────────┐  │    │  ┌─────────────────────────────┐    │ │
│  │  │  topic_hub.py         │  │    │  │  FastAPI Application        │    │ │
│  │  │  - fetch command      │  │◄──►│  │  - REST API Routes          │    │ │
│  │  │  - list command       │  │    │  │  - Static Files             │    │ │
│  │  │  - config command     │  │    │  │                             │    │ │
│  │  └───────────────────────┘  │    │  └─────────────────────────────┘    │ │
│  │                             │    │                                     │ │
│  │  ┌───────────────────────┐  │    │  ┌─────────────────────────────┐    │ │
│  │  │  direct SQLite        │  │    │  │  Next.js Frontend           │    │ │
│  │  │  access (core/)       │  │    │  │  - Dashboard UI             │    │ │
│  │  └───────────────────────┘  │    │  │  - Topic Browser            │    │ │
│  └─────────────────────────────┘    │  └─────────────────────────────┘    │ │
│                                     └─────────────────────────────────────┘ │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                      Data Layer (本地文件存储)                        │   │
│  │  ┌────────────────────────────────────────────────────────────────┐ │   │
│  │  │  data/                                                         │ │   │
│  │  │  ├── topic_hub.db          # SQLite 数据库 ( topics/platforms ) │ │   │
│  │  │  ├── cache/                # 本地文件缓存                       │ │   │
│  │  │  │   ├── topics_latest.json # API 响应缓存                     │ │   │
│  │  │  │   ├── platform_*.json    # 平台数据缓存                     │ │   │
│  │  │  │   └── stats_*.json       # 统计缓存                         │ │   │
│  │  │  ├── queue/                # 本地文件队列 (SQLite 实现)          │ │   │
│  │  │  │   └── task_queue.db    # 异步任务队列                       │ │   │
│  │  │  └── cookies/              # Cookie 存储                       │ │   │
│  │  └────────────────────────────────────────────────────────────────┘ │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                      Scheduler (APScheduler 进程内)                   │   │
│  │  - fetch_all_platforms()  # 每5分钟抓取所有平台                       │   │
│  │  - cleanup_old_data()     # 每天凌晨清理旧数据                        │   │
│  │  - process_queue()        # 每30秒处理任务队列                        │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 目录结构

```
topic-hub/
├── core/                             # 核心模块 (CLI + Web 共用)
│   ├── __init__.py
│   ├── base.py                       # BaseSpider (现有)
│   ├── models.py                     # HotTopic dataclass → SQLAlchemy model
│   ├── auth.py                       # Cookie 管理 (现有)
│   ├── storage.py                    # 扩展 SQLite 支持
│   ├── database.py                   # SQLAlchemy 数据库连接
│   ├── cache.py                      # 本地文件缓存实现
│   ├── queue.py                      # 本地文件队列实现
│   └── browser_pool.py               # Playwright 浏览器连接池
│
├── platforms/                        # 爬虫实现 (现有，无修改)
│   ├── discovery.py
│   ├── weibo.py
│   ├── baidu.py
│   ├── bilibili.py
│   ├── github.py
│   └── ...
│
├── cli/                              # 命令行模块 (从 topic_hub.py 重构)
│   ├── __init__.py
│   ├── main.py                       # CLI 入口
│   ├── commands/
│   │   ├── __init__.py
│   │   ├── fetch.py                  # 抓取命令
│   │   ├── list.py                   # 列表平台
│   │   └── config.py                 # 配置管理
│   └── formatters.py                 # 输出格式化
│
├── web/                              # Web 服务 (新增)
│   ├── backend/
│   │   ├── app/
│   │   │   ├── __init__.py
│   │   │   ├── main.py               # FastAPI 入口
│   │   │   ├── config.py             # 配置
│   │   │   ├── dependencies.py       # 依赖注入
│   │   │   ├── api/
│   │   │   │   ├── __init__.py
│   │   │   │   └── v1/
│   │   │   │       ├── __init__.py
│   │   │   │       ├── topics.py     # 话题 API
│   │   │   │       ├── platforms.py  # 平台 API
│   │   │   │       └── stats.py      # 统计 API
│   │   │   ├── services/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── topic_service.py
│   │   │   │   ├── cache_service.py  # 缓存服务
│   │   │   │   └── spider_service.py
│   │   │   └── scheduler.py          # APScheduler 配置
│   └── frontend/                     # Next.js 前端
│       ├── src/
│       │   ├── app/
│       │   ├── components/
│       │   ├── lib/
│       │   └── types/
│       ├── package.json
│       └── next.config.js
│
├── data/                             # 数据目录
│   ├── topic_hub.db                  # SQLite 主数据库
│   ├── cache/                        # 本地文件缓存
│   ├── queue/                        # 本地文件队列
│   └── cookies/                      # Cookie 存储
│
├── tests/
├── topic_hub.py                      # 向后兼容入口
├── pyproject.toml                    # 项目配置 + uv 依赖管理
├── uv.lock                           # uv 锁定文件
└── README.md
```

---

## Browser Pool 设计

Playwright 浏览器实例是资源密集型的（每个实例占用 100-300MB 内存）。Web 模式下需要限制并发浏览器实例数，避免资源耗尽。

### 实现方案

```python
# core/browser_pool.py
from playwright.async_api import async_playwright, BrowserContext
from asyncio import Semaphore
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class BrowserPool:
    """
    Playwright 浏览器连接池

    限制并发浏览器实例数，避免资源耗尽。
    适用于单机部署场景，建议 max_concurrent=2-3。
    """

    def __init__(self, max_concurrent: int = 2):
        self.max_concurrent = max_concurrent
        self.semaphore = Semaphore(max_concurrent)
        self._playwright = None
        self._browser = None
        self._initialized = False

    async def init(self) -> None:
        """初始化 Playwright 和浏览器实例"""
        if self._initialized:
            return

        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(
            headless=True,
            # 禁用 GPU 和沙箱，减少资源占用
            args=[
                "--disable-gpu",
                "--disable-dev-shm-usage",
                "--disable-setuid-sandbox",
                "--no-sandbox",
            ]
        )
        self._initialized = True
        logger.info(f"Browser pool initialized (max_concurrent={self.max_concurrent})")

    async def acquire(self) -> BrowserContext:
        """
        获取一个浏览器上下文

        如果并发数已达上限，会等待直到有资源释放。
        """
        await self.semaphore.acquire()
        try:
            context = await self._browser.new_context(
                # 减少内存占用的配置
                viewport={"width": 1280, "height": 720},
                # 不加载图片等资源（可在 spider 中单独配置）
                # bypass_csp=True,
            )
            return context
        except Exception:
            self.semaphore.release()
            raise

    async def release(self, context: BrowserContext) -> None:
        """释放浏览器上下文"""
        try:
            await context.close()
        finally:
            self.semaphore.release()

    async def close(self) -> None:
        """关闭浏览器池"""
        if self._browser:
            await self._browser.close()
            self._browser = None
        if self._playwright:
            await self._playwright.stop()
            self._playwright = None
        self._initialized = False
        logger.info("Browser pool closed")


# 全局单例（懒加载）
_browser_pool: Optional[BrowserPool] = None


async def get_browser_pool() -> BrowserPool:
    """获取全局浏览器池实例"""
    global _browser_pool
    if _browser_pool is None:
        _browser_pool = BrowserPool(max_concurrent=2)
        await _browser_pool.init()
    return _browser_pool


async def close_browser_pool() -> None:
    """关闭全局浏览器池"""
    global _browser_pool
    if _browser_pool:
        await _browser_pool.close()
        _browser_pool = None
```

### 使用示例

```python
# 在 Spider 中使用 BrowserPool
from core.browser_pool import get_browser_pool

class WeiboSpider(BaseSpider):
    async def extract(self, page):
        # page 由 BaseSpider._fetch_once 传入
        # 内部使用 BrowserPool 管理上下文
        pass

# BaseSpider 集成 BrowserPool
class BaseSpider:
    async def _fetch_once(self):
        pool = await get_browser_pool()
        context = await pool.acquire()
        try:
            page = await context.new_page()
            # ... 抓取逻辑
        finally:
            await pool.release(context)
```

### 配置建议

```python
# 根据部署环境调整并发数
BROWSER_POOL_CONFIG = {
    "development": {"max_concurrent": 1},   # 开发环境
    "testing": {"max_concurrent": 1},       # 测试环境
    "production": {"max_concurrent": 2},    # 生产环境（单机）
    "high_capacity": {"max_concurrent": 3}, # 高配服务器
}
```

---

## uv 依赖管理

### pyproject.toml 配置

```toml
[project]
name = "topic-hub"
version = "0.2.0"
description = "CLI and Web service for scraping hot topics from Chinese social media"
readme = "README.md"
requires-python = ">=3.10"
license = {text = "MIT"}
authors = [
    {name = "Your Name", email = "your.email@example.com"}
]

# 核心依赖（CLI 和 Web 共用）
dependencies = [
    "playwright>=1.40.0",
    "sqlalchemy>=2.0.0",
    "pydantic>=2.0.0",
    "pydantic-settings>=2.0.0",
    "filelock>=3.13.0",          # 跨平台文件锁
    "click>=8.1.0",
    "rich>=13.0.0",
    "python-dateutil>=2.8.0",
]

[project.optional-dependencies]
# Web 模块额外依赖
web = [
    "fastapi>=0.104.0",
    "uvicorn[standard]>=0.24.0",
    "apscheduler>=3.10.0",
    "jinja2>=3.1.0",
]

# 开发依赖
dev = [
    "pytest>=7.4.0",
    "pytest-asyncio>=0.21.0",
    "pytest-cov>=4.1.0",
    "ruff>=0.1.0",
    "mypy>=1.7.0",
    "types-python-dateutil",
]

[project.scripts]
topic-hub = "cli.main:main"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.uv]
# uv 配置
python-preference = "only-managed"

[tool.uv.pip]
# pip 兼容层配置
generate-hashes = true

[tool.ruff]
line-length = 100
target-version = "py310"

[tool.ruff.lint]
select = ["E", "F", "I", "N", "W", "UP", "B", "C4", "SIM"]
ignore = ["E501"]

[tool.mypy]
python_version = "3.10"
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = true

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
```

### 常用 uv 命令

```bash
# 安装 uv 工具
curl -LsSf https://astral.sh/uv/install.sh | sh

# 创建虚拟环境并安装依赖
uv sync                      # 安装所有依赖（包括 dev）
uv sync --no-dev             # 仅安装生产依赖
uv sync --extra web          # 安装包含 web 额外依赖

# 添加依赖
uv add playwright
uv add --dev pytest
uv add --optional web fastapi

# 移除依赖
uv remove playwright

# 更新依赖
uv lock                      # 更新 uv.lock
uv sync --upgrade            # 升级并安装

# 运行命令
uv run python topic_hub.py --list
uv run python -m pytest

# 安装 playwright 浏览器
uv run playwright install chromium

# 构建（如需要）
uv build

# 发布（如需要）
uv publish
```

### uv.lock

uv 会自动生成 `uv.lock` 文件锁定所有依赖的确切版本，确保环境一致性：

```bash
# 锁定依赖版本
uv lock

# 从锁定文件安装（确保一致性）
uv sync --frozen
```

---

## 本地文件缓存设计

### 实现方案

使用 **diskcache** 库（纯 Python，SQLite 后端）或自研 JSON 文件缓存：

```python
# core/cache.py
import json
import os
import time
from pathlib import Path
from typing import Any, Optional
import fcntl  # 文件锁

class FileCache:
    """本地文件缓存 - 基于 JSON 文件实现"""

    def __init__(self, cache_dir: str = "data/cache"):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _get_path(self, key: str) -> Path:
        """获取缓存文件路径"""
        # 对 key 进行哈希，避免文件名过长
        safe_key = key.replace("/", "_").replace(":", "_")
        return self.cache_dir / f"{safe_key}.json"

    def get(self, key: str) -> Optional[Any]:
        """获取缓存值"""
        path = self._get_path(key)
        if not path.exists():
            return None

        try:
            with open(path, "r") as f:
                # 获取文件锁
                fcntl.flock(f.fileno(), fcntl.LOCK_SH)
                data = json.load(f)
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)

            # 检查过期时间
            if data.get("expire_at", 0) < time.time():
                path.unlink(missing_ok=True)
                return None

            return data["value"]
        except (json.JSONDecodeError, KeyError):
            path.unlink(missing_ok=True)
            return None

    def set(self, key: str, value: Any, ttl: int = 300) -> None:
        """设置缓存值，ttl 单位秒，默认5分钟"""
        path = self._get_path(key)
        data = {
            "value": value,
            "expire_at": time.time() + ttl,
            "created_at": time.time()
        }

        with open(path, "w") as f:
            # 获取排他锁
            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
            json.dump(data, f)
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)

    def delete(self, key: str) -> None:
        """删除缓存"""
        path = self._get_path(key)
        path.unlink(missing_ok=True)

    def clear(self) -> None:
        """清空所有缓存"""
        for f in self.cache_dir.glob("*.json"):
            f.unlink()


# 使用 diskcache 的替代方案（更成熟）
# pip install diskcache
from diskcache import Cache

class DiskCache:
    """基于 diskcache 的本地缓存"""

    def __init__(self, cache_dir: str = "data/cache"):
        self.cache = Cache(cache_dir)

    def get(self, key: str, default=None):
        return self.cache.get(key, default=default)

    def set(self, key: str, value: Any, expire: int = 300):
        """expire: 过期时间（秒）"""
        self.cache.set(key, value, expire=expire)

    def delete(self, key: str):
        self.cache.delete(key)
```

### 跨平台文件锁实现

使用 `filelock` 库实现跨平台文件锁（支持 Windows/Linux/macOS）：

```python
# core/cache.py
from filelock import FileLock, Timeout
from pathlib import Path
from typing import Any, Optional
import json
import time

class FileCache:
    """本地文件缓存 - 基于 JSON 文件实现，支持跨平台"""

    def __init__(self, cache_dir: str = "data/cache"):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        # 锁文件单独存放，避免污染缓存目录
        self.lock_dir = self.cache_dir / ".locks"
        self.lock_dir.mkdir(exist_ok=True)

    def _get_path(self, key: str) -> Path:
        """获取缓存文件路径"""
        safe_key = key.replace("/", "_").replace(":", "_")
        return self.cache_dir / f"{safe_key}.json"

    def _get_lock_path(self, key: str) -> Path:
        """获取锁文件路径"""
        safe_key = key.replace("/", "_").replace(":", "_")
        return self.lock_dir / f"{safe_key}.lock"

    def get(self, key: str) -> Optional[Any]:
        """获取缓存值"""
        path = self._get_path(key)
        lock_path = self._get_lock_path(key)

        if not path.exists():
            return None

        try:
            # 使用文件锁保证并发安全（跨平台）
            with FileLock(str(lock_path), timeout=5):
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)

                # 检查过期时间
                if data.get("expire_at", 0) < time.time():
                    path.unlink(missing_ok=True)
                    lock_path.unlink(missing_ok=True)
                    return None

                return data["value"]
        except (Timeout, json.JSONDecodeError, KeyError):
            # 锁超时或文件损坏，清理后返回 None
            path.unlink(missing_ok=True)
            return None

    def set(self, key: str, value: Any, ttl: int = 300) -> None:
        """设置缓存值，ttl 单位秒，默认5分钟"""
        path = self._get_path(key)
        lock_path = self._get_lock_path(key)
        data = {
            "value": value,
            "expire_at": time.time() + ttl,
            "created_at": time.time()
        }

        with FileLock(str(lock_path), timeout=5):
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)

    def delete(self, key: str) -> None:
        """删除缓存"""
        path = self._get_path(key)
        lock_path = self._get_lock_path(key)
        path.unlink(missing_ok=True)
        lock_path.unlink(missing_ok=True)

    def clear(self) -> None:
        """清空所有缓存"""
        for f in self.cache_dir.glob("*.json"):
            f.unlink()
        for f in self.lock_dir.glob("*.lock"):
            f.unlink()
```

**依赖更新**：`pyproject.toml` 中添加 `filelock>=3.13.0`

### 缓存键设计

```python
# 缓存策略
CACHE_TTL = {
    "topics:latest": 300,           # 5分钟
    "topics:{platform}": 300,       # 5分钟
    "platforms:list": 3600,         # 1小时
    "platforms:{name}:status": 60,  # 1分钟
    "stats:overview": 600,          # 10分钟
    "stats:trending": 1800,         # 30分钟
}
```

---

## 本地文件队列设计

### 实现方案

使用 SQLite 作为队列存储（可靠、支持并发）：

```python
# core/queue.py
import json
import sqlite3
from datetime import datetime
from typing import Optional, Dict, Any, List
from contextlib import contextmanager
from pathlib import Path

class SQLiteQueue:
    """基于 SQLite 的本地文件队列"""

    def __init__(self, db_path: str = "data/queue/task_queue.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    @contextmanager
    def _get_conn(self):
        conn = sqlite3.connect(str(self.db_path), timeout=30.0)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init_db(self) -> None:
        """初始化队列表"""
        with self._get_conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_type VARCHAR(50) NOT NULL,
                    payload JSON NOT NULL,
                    status VARCHAR(20) DEFAULT 'pending',  -- pending, processing, completed, failed
                    priority INTEGER DEFAULT 0,
                    retry_count INTEGER DEFAULT 0,
                    max_retries INTEGER DEFAULT 3,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    scheduled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    processed_at TIMESTAMP,
                    error_message TEXT
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_tasks_status_scheduled
                ON tasks(status, scheduled_at)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_tasks_type
                ON tasks(task_type)
            """)

    def enqueue(
        self,
        task_type: str,
        payload: Dict[str, Any],
        priority: int = 0,
        delay_seconds: int = 0
    ) -> int:
        """
        添加任务到队列

        Args:
            task_type: 任务类型（如 'fetch_platform', 'cleanup'）
            payload: 任务参数
            priority: 优先级（数字越大优先级越高）
            delay_seconds: 延迟执行秒数

        Returns:
            任务 ID
        """
        scheduled_at = datetime.now()
        if delay_seconds > 0:
            from datetime import timedelta
            scheduled_at += timedelta(seconds=delay_seconds)

        with self._get_conn() as conn:
            cursor = conn.execute(
                """
                INSERT INTO tasks (task_type, payload, priority, scheduled_at)
                VALUES (?, ?, ?, ?)
                """,
                (task_type, json.dumps(payload), priority, scheduled_at)
            )
            return cursor.lastrowid

    def dequeue(self, task_types: Optional[List[str]] = None) -> Optional[Dict[str, Any]]:
        """
        从队列中取出一个待执行的任务

        Args:
            task_types: 筛选特定类型的任务，None 表示不限类型

        Returns:
            任务字典或 None
        """
        with self._get_conn() as conn:
            # 使用事务保证原子性
            conn.execute("BEGIN IMMEDIATE")

            try:
                # 构建查询
                if task_types:
                    placeholders = ",".join("?" * len(task_types))
                    type_filter = f"AND task_type IN ({placeholders})"
                    params = (*task_types, datetime.now())
                else:
                    type_filter = ""
                    params = (datetime.now(),)

                # 查找最优先的待执行任务
                cursor = conn.execute(
                    f"""
                    SELECT * FROM tasks
                    WHERE status = 'pending'
                    AND scheduled_at <= ?
                    {type_filter}
                    ORDER BY priority DESC, created_at ASC
                    LIMIT 1
                    """,
                    params
                )
                row = cursor.fetchone()

                if not row:
                    conn.execute("COMMIT")
                    return None

                # 标记为处理中
                conn.execute(
                    """
                    UPDATE tasks
                    SET status = 'processing', processed_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                    """,
                    (row["id"],)
                )
                conn.execute("COMMIT")

                return {
                    "id": row["id"],
                    "task_type": row["task_type"],
                    "payload": json.loads(row["payload"]),
                    "priority": row["priority"],
                    "retry_count": row["retry_count"],
                    "max_retries": row["max_retries"],
                    "created_at": row["created_at"]
                }
            except Exception:
                conn.execute("ROLLBACK")
                raise

    def complete(self, task_id: int, success: bool = True, error: Optional[str] = None) -> None:
        """
        标记任务完成或失败

        Args:
            task_id: 任务 ID
            success: 是否成功
            error: 错误信息（失败时）
        """
        with self._get_conn() as conn:
            if success:
                conn.execute(
                    """
                    UPDATE tasks
                    SET status = 'completed'
                    WHERE id = ?
                    """,
                    (task_id,)
                )
            else:
                # 检查是否需要重试
                row = conn.execute(
                    "SELECT retry_count, max_retries FROM tasks WHERE id = ?",
                    (task_id,)
                ).fetchone()

                if row and row["retry_count"] < row["max_retries"]:
                    # 重试：延迟60秒
                    conn.execute(
                        """
                        UPDATE tasks
                        SET status = 'pending',
                            retry_count = retry_count + 1,
                            scheduled_at = datetime(CURRENT_TIMESTAMP, '+60 seconds'),
                            error_message = ?
                        WHERE id = ?
                        """,
                        (error, task_id)
                    )
                else:
                    # 标记为失败
                    conn.execute(
                        """
                        UPDATE tasks
                        SET status = 'failed', error_message = ?
                        WHERE id = ?
                        """,
                        (error, task_id)
                    )

    def get_stats(self) -> Dict[str, int]:
        """获取队列统计"""
        with self._get_conn() as conn:
            cursor = conn.execute(
                """
                SELECT status, COUNT(*) as count
                FROM tasks
                GROUP BY status
                """
            )
            stats = {row["status"]: row["count"] for row in cursor.fetchall()}
            return {
                "pending": stats.get("pending", 0),
                "processing": stats.get("processing", 0),
                "completed": stats.get("completed", 0),
                "failed": stats.get("failed", 0)
            }

    def cleanup(self, days: int = 7) -> int:
        """清理已完成的旧任务"""
        with self._get_conn() as conn:
            cursor = conn.execute(
                """
                DELETE FROM tasks
                WHERE status IN ('completed', 'failed')
                AND created_at < datetime(CURRENT_TIMESTAMP, '-{} days')
                """.format(days)
            )
            return cursor.rowcount
```

### 使用示例

```python
# 添加抓取任务
queue = SQLiteQueue()
task_id = queue.enqueue(
    task_type="fetch_platform",
    payload={"platform_name": "weibo"},
    priority=1
)

# 处理任务
task = queue.dequeue(["fetch_platform"])
if task:
    try:
        # 执行任务
        result = await fetch_platform(task["payload"]["platform_name"])
        queue.complete(task["id"], success=True)
    except Exception as e:
        queue.complete(task["id"], success=False, error=str(e))
```

---

## 数据库设计 (SQLite)

### 多文件架构

```
data/
├── topic_hub.db          # 主数据库（topics, platforms）
├── queue/
│   └── task_queue.db     # 任务队列数据库
└── cache/                # 文件缓存目录
    └── *.json
```

### SQLAlchemy 模型（主数据库）

```python
# core/models.py
from sqlalchemy import String, Integer, DateTime, JSON, ForeignKey, Index
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from datetime import datetime
from typing import Optional, Dict, Any

class Base(DeclarativeBase):
    pass

class Platform(Base):
    """平台配置表"""
    __tablename__ = "platforms"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(100))
    description: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    is_active: Mapped[bool] = mapped_column(default=True)
    requires_auth: Mapped[bool] = mapped_column(default=False)
    spider_class: Mapped[str] = mapped_column(String(100))
    spider_config: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    fetch_interval_minutes: Mapped[int] = mapped_column(default=30)
    last_fetch_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    last_fetch_status: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        default=datetime.utcnow, onupdate=datetime.utcnow
    )


class Topic(Base):
    """话题数据表"""
    __tablename__ = "topics"

    id: Mapped[int] = mapped_column(primary_key=True)
    platform_id: Mapped[int] = mapped_column(ForeignKey("platforms.id"))
    external_id: Mapped[str] = mapped_column(String(100), index=True)
    title: Mapped[str] = mapped_column(String(500), index=True)
    rank: Mapped[int] = mapped_column(index=True)
    hot_value: Mapped[Optional[str]] = mapped_column(String(100))
    url: Mapped[Optional[str]] = mapped_column(String(1000))
    category: Mapped[Optional[str]] = mapped_column(String(100))
    extra_data: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    fetch_time: Mapped[datetime] = mapped_column(index=True)

    __table_args__ = (
        Index("ix_topics_platform_fetch", "platform_id", "fetch_time"),
    )
```

### SQLite 优化配置

```python
# core/database.py
from sqlalchemy import create_engine, event

SQLITE_PRAGMAS = [
    "PRAGMA journal_mode=WAL",        # 写前日志，提高并发
    "PRAGMA synchronous=NORMAL",      # 同步模式
    "PRAGMA cache_size=-64000",       # 64MB 缓存
    "PRAGMA foreign_keys=ON",
    "PRAGMA temp_store=memory",
    "PRAGMA mmap_size=30000000000",   # 内存映射
]

def init_engine(db_path: str = "data/topic_hub.db"):
    engine = create_engine(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False},
        echo=False
    )

    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_conn, connection_record):
        cursor = dbapi_conn.cursor()
        for pragma in SQLITE_PRAGMAS:
            cursor.execute(pragma)
        cursor.close()

    return engine
```

---

## API 设计

### RESTful Endpoints

```yaml
Base URL: /api/v1

# Topics
GET    /topics                    # 获取最新话题列表（带缓存）
GET    /topics?platform=weibo     # 按平台筛选
GET    /topics?limit=50&offset=0  # 分页
GET    /topics?date=2026-03-21    # 指定日期
GET    /topics/{id}               # 获取单个话题详情

# Platforms
GET    /platforms                 # 获取所有平台列表（带缓存）
GET    /platforms/{name}          # 获取平台详情
GET    /platforms/{name}/topics   # 获取平台最新话题
POST   /platforms/{name}/fetch    # 手动触发抓取（加入队列）
GET    /platforms/{name}/status   # 获取平台状态

# Stats
GET    /stats/overview            # 概览统计（带缓存）
GET    /stats/trending            # 热门趋势
GET    /stats/platforms/{name}    # 平台历史统计

# Queue (管理)
GET    /admin/queue               # 队列状态
POST   /admin/queue/cleanup       # 清理已完成任务
GET    /admin/cache               # 缓存状态
POST   /admin/cache/clear         # 清空缓存
```

### 响应示例

```typescript
// GET /api/v1/topics
{
  "data": [...],
  "pagination": {
    "total": 500,
    "limit": 50,
    "offset": 0,
    "has_more": true
  },
  "meta": {
    "cached_at": "2026-03-21T10:30:00Z",
    "cache_ttl": 300
  }
}

// GET /admin/queue
{
  "pending": 5,
  "processing": 1,
  "completed": 1234,
  "failed": 2
}
```

---

## CLI 功能保留 (向后兼容)

### 命令结构

```bash
# 原有命令完全保留
topic_hub.py --list                              # 列出平台
topic_hub.py weibo -n 10                         # 抓取微博
topic_hub.py weibo xiaohongshu -o topics.json    # 多平台 + 输出
topic_hub.py weibo --db                          # 保存到数据库
topic_hub.py xiaohongshu --visible               # 调试模式
topic_hub.py xiaohongshu --relogin               # 重新登录

# 新增命令
topic_hub.py web --start                         # 启动 Web 服务
topic_hub.py web --stop                          # 停止 Web 服务
topic_hub.py stats                               # 显示统计信息
topic_hub.py cleanup --days 7                    # 清理旧数据

# 管理命令
topic_hub.py admin queue                         # 查看队列状态
topic_hub.py admin cache --clear                 # 清空缓存
```

---

## 定时任务与队列处理 (APScheduler)

### 调度器配置

```python
# web/backend/app/scheduler.py
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger

scheduler = AsyncIOScheduler()

async def scheduled_fetch_all():
    """定时：将所有平台抓取任务加入队列"""
    queue = SQLiteQueue()
    platforms = get_active_platforms()

    for platform in platforms:
        # 检查是否已经存在待处理的任务
        # 避免重复添加
        queue.enqueue(
            task_type="fetch_platform",
            payload={"platform_name": platform.name},
            priority=1
        )

async def process_task_queue():
    """定时：处理任务队列"""
    queue = SQLiteQueue()
    cache = FileCache()

    # 每次处理最多10个任务
    for _ in range(10):
        task = queue.dequeue()
        if not task:
            break

        try:
            if task["task_type"] == "fetch_platform":
                result = await execute_fetch_task(task["payload"])

                # 更新缓存
                platform = task["payload"]["platform_name"]
                cache.delete(f"topics:{platform}")
                cache.delete("topics:latest")

            queue.complete(task["id"], success=True)
        except Exception as e:
            queue.complete(task["id"], success=False, error=str(e))

async def scheduled_cleanup():
    """定时：清理旧数据和缓存"""
    # 清理数据库
    cutoff = datetime.now() - timedelta(days=30)
    await delete_topics_before(cutoff)

    # 清理队列
    queue = SQLiteQueue()
    queue.cleanup(days=7)

    # 清理过期缓存（由缓存自动处理）

# 注册任务
scheduler.add_job(
    scheduled_fetch_all,
    trigger=IntervalTrigger(minutes=5),
    id="fetch_all",
    replace_existing=True
)

scheduler.add_job(
    process_task_queue,
    trigger=IntervalTrigger(seconds=30),
    id="process_queue",
    replace_existing=True
)

scheduler.add_job(
    scheduled_cleanup,
    trigger=CronTrigger(hour=2, minute=0),
    id="cleanup",
    replace_existing=True
)
```

---

## 部署方案

### 方式一：纯 CLI 模式

```bash
# 克隆项目
git clone https://github.com/yourname/topic-hub.git
cd topic-hub

# 安装依赖（uv 自动创建虚拟环境）
uv sync

# 安装 playwright 浏览器
uv run playwright install chromium

# 正常使用
uv run python topic_hub.py weibo -n 10
```

### 方式二：Web 模式

```bash
# 安装包含 Web 依赖
uv sync --extra web

# 启动 Web 服务（包含调度器）
uv run python topic_hub.py web --start --port 8080

# 或单独启动后端
uv run python -m web.backend.app.main --port 8000

# 前端开发（需要 Node.js）
cd web/frontend
npm install
npm run dev
```

### 方式三：Docker（使用 uv）

```dockerfile
# Dockerfile
FROM ghcr.io/astral-sh/uv:python3.11-bookworm-slim

WORKDIR /app

# 启用字节码编译（加速启动）
ENV UV_COMPILE_BYTECODE=1

# 先复制依赖配置，利用 Docker 缓存层
COPY pyproject.toml uv.lock ./

# 安装依赖（不包含开发依赖）
RUN uv sync --frozen --no-dev --extra web

# 复制项目代码
COPY . .

# 数据卷挂载点
VOLUME ["/app/data"]

# 使用 uv run 启动
CMD ["uv", "run", "--no-dev", "python", "topic_hub.py", "web", "--start", "--host", "0.0.0.0"]
```

```yaml
# docker-compose.yml
version: '3.8'

services:
  topic-hub:
    build: .
    ports:
      - "8000:8000"
    volumes:
      - ./data:/app/data    # SQLite + 缓存 + 队列
    environment:
      - DATABASE_URL=sqlite:///data/topic_hub.db
      - QUEUE_URL=sqlite:///data/queue/task_queue.db
      - CACHE_DIR=/app/data/cache
      - UV_NO_SYNC=1        # Docker 内不重复 sync
```

### 开发环境设置

```bash
# 1. 安装 uv
curl -LsSf https://astral.sh/uv/install.sh | sh

# 2. 克隆项目
git clone https://github.com/yourname/topic-hub.git
cd topic-hub

# 3. 安装所有依赖（包含开发依赖）
uv sync --all-extras

# 4. 安装浏览器
uv run playwright install chromium

# 5. 运行测试
uv run pytest

# 6. 代码检查
uv run ruff check .
uv run ruff format .
uv run mypy .

# 7. 启动开发服务器
uv run python topic_hub.py web --start --reload
```

---

## 开发计划

### Phase 1: 核心重构 (Week 1)
- [ ] 实现本地文件缓存 (core/cache.py) - 使用 filelock
- [ ] 实现本地文件队列 (core/queue.py)
- [ ] 实现浏览器连接池 (core/browser_pool.py)
- [ ] 将 core/models.py 迁移到 SQLAlchemy
- [ ] CLI 功能完整测试

### Phase 2: Web 后端 (Week 2)
- [ ] 搭建 FastAPI 项目结构
- [ ] 集成缓存和队列服务
- [ ] 实现 Topics 和 Platforms API
- [ ] APScheduler 定时任务

### Phase 3: Web 前端 (Week 3)
- [ ] 搭建 Next.js 项目
- [ ] 实现首页话题列表
- [ ] 平台详情页和历史趋势

### Phase 4: 集成与优化 (Week 4)
- [ ] CLI 与 Web 数据互通验证
- [ ] Docker 配置
- [ ] 性能测试和优化

---

## 决策记录

1. **为什么用本地文件缓存而不是 Redis?**
   - 无需额外服务，单文件部署
   - filelock + JSON 实现简单，跨平台兼容
   - 足够支撑单用户/小团队使用
   - 可随时迁移到 Redis（接口兼容）

2. **为什么用本地文件队列而不是 Redis/Celery?**
   - SQLite 队列支持并发和持久化
   - 无需额外依赖，纯 Python 实现
   - 支持延迟任务、重试机制
   - 可视化队列状态（直接查 SQLite）

3. **数据库为何分多个文件?**
   - `topic_hub.db`: 核心业务数据
   - `queue/task_queue.db`: 队列独立，避免阻塞主库
   - `cache/`: 缓存文件可随时删除重建

4. **如何保证并发安全?**
   - SQLite WAL 模式支持读写并发
   - 队列使用 `BEGIN IMMEDIATE` 事务
   - 缓存使用 filelock 跨平台文件锁

5. **为什么需要 BrowserPool?**
   - Playwright 每个实例占用 100-300MB 内存
   - 限制并发避免资源耗尽
   - Semaphore 实现简单，超额请求排队等待
   - 单机部署建议 max_concurrent=2-3

6. **为什么用 filelock 而不是 fcntl?**
   - fcntl 仅限 Unix 系统，Windows 不支持
   - filelock 跨平台（Windows/Linux/macOS）
   - API 简单，timeout 支持良好
   - 成熟稳定，被众多项目使用

---

*设计方案完成，等待审核*
