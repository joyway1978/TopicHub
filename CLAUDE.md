# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Topic Hub is a Python CLI tool that uses Playwright to scrape hot topics from Chinese social media platforms (Weibo, Xiaohongshu, Zhihu). It features a plugin-based architecture where new platforms can be added by creating a single file.

## Architecture

### Core Components

**`core/base.py`** - Abstract base class `BaseSpider` that all platform spiders must inherit from. Key methods:
- `extract(page)` - Extract raw data from Playwright Page (async, must implement)
- `parse(raw_items)` - Parse raw data into HotTopic objects (must implement)
- `login(context)` - Handle login flow for platforms requiring authentication
- `_ensure_logged_in()` - Automatic login detection and cookie management

**`core/models.py`** - Dataclass `HotTopic` with standardized fields: id, platform, rank, title, url, hot_value, category, created_at, extra

**`core/auth.py`** - `AuthManager` handles cookie persistence in `data/cookies/{platform}.json`

**`core/storage.py`** - `StorageManager` provides save methods: JSON, CSV, SQLite

**`core/context.py`** - `PlaywrightContext` async context manager for browser lifecycle

### Platform Auto-Discovery

**`platforms/discovery.py`** - Uses `discover_spiders()` to scan `platforms/` directory and auto-register any class inheriting from `BaseSpider`. No manual registration needed when adding new platforms.

### Platform Implementation Pattern

Each platform in `platforms/{name}.py` follows this structure:
```python
class ExampleSpider(BaseSpider):
    name = "example"              # CLI identifier
    display_name = "示例平台"      # Display name
    requires_login = False        # Whether login is required
    login_url = "https://..."     # Login page URL (if requires_login)
    login_check_selector = ".user-avatar"  # Element indicating logged-in state
    default_url = "https://..."   # Target page for scraping

    async def extract(self, page: Page) -> List[Dict[str, Any]]:
        # Use page.evaluate() or page.query_selector() to extract data
        pass

    def parse(self, raw_items: List[Dict[str, Any]]) -> List[HotTopic]:
        # Convert raw data to HotTopic objects
        pass
```

## Common Commands

```bash
# Run all unit tests (skip integration tests)
python -m pytest tests/ -v -m "not integration"

# Run specific test file
python -m pytest tests/platforms/test_weibo.py -v

# Run single test
python -m pytest tests/ -v -k "test_parse_method"

# Run with coverage
python -m pytest tests/ -m "not integration" --cov=core --cov=platforms

# CLI usage
python topic_hub.py --list                    # List available platforms
python topic_hub.py weibo -n 10               # Fetch 10 topics from Weibo
python topic_hub.py weibo xiaohongshu         # Fetch multiple platforms
python topic_hub.py weibo -o topics.json      # Save to JSON
python topic_hub.py weibo --db                # Save to SQLite
python topic_hub.py xiaohongshu --visible     # Show browser window (debug)
python topic_hub.py xiaohongshu --relogin     # Force re-login
```

## Adding a New Platform

1. Create `platforms/{platform_name}.py`
2. Inherit from `BaseSpider`
3. Implement `extract()` and `parse()` methods
4. Set class attributes: `name`, `display_name`, `default_url`
5. If login required: set `requires_login = True`, `login_url`, `login_check_selector`
6. Create tests in `tests/platforms/test_{platform_name}.py`
7. Run `python topic_hub.py --list` to verify auto-discovery

## Testing Guidelines

- Unit tests use mocked Playwright (no real browser)
- Integration tests marked with `@pytest.mark.integration` require network and real browser
- Test files follow pattern: `tests/platforms/test_{platform}.py` for platform tests
- Always run with `-m "not integration"` for quick feedback during development

## Data Flow

1. CLI (`topic_hub.py`) receives platform names
2. `discover_spiders()` finds spider classes
3. `BaseSpider.fetch()` manages retry logic and calls `_fetch_once()`
4. `_fetch_once()` creates Playwright context, handles login if needed
5. `extract(page)` scrapes data using JavaScript evaluation
6. `parse()` converts to standardized `HotTopic` objects
7. Output formatted and saved via `StorageManager`

## Important Files

- `pytest.ini` - Test configuration with markers for integration tests
- `requirements.txt` - Dependencies: playwright, pytest, pytest-asyncio
- `data/cookies/` - Cookie storage (gitignored)
- `data/topics.db` - SQLite database (gitignored)

## Development Rules

1. **Always work on a feature branch, never directly on main**
   - Create a new branch: `git checkout -b feature/description`
   - Make changes and ensure all tests pass
   - Push branch and create PR: `gh pr create --title "..." --body "..."`
   - Merge via PR to main branch after review
   - Never commit directly to main branch

2. **All changes must include corresponding test updates**
   - When modifying code, update both unit tests and integration tests as needed
   - All unit tests must pass: `python -m pytest tests/ -v -m "not integration"`
   - Integration tests should also pass where applicable
   - No code changes without corresponding test coverage

## Communication Rules

- **所有交互必须使用中文** —— 包括代码审查、计划审核、文档更新等所有对话
- **代码注释使用英文** —— 保持技术一致性，便于国际协作
- 变量名、函数名、类名使用英文（Python惯例）
- Commit message 可以使用英文（保持git历史一致性）或中文

## Development Workflow (Required)

All feature development must follow this workflow:

```
1. Feature Planning
   ↓ 编写设计文档/计划 (功能规格、技术方案)

2. /plan-ceo-review
   ↓ 战略/产品层面审核 (CEO视角：需求合理性、用户价值)

3. /plan-eng-review
   ↓ 架构/工程层面审核 (Eng视角：技术方案、扩展性、风险)

4. Development
   ↓ 编写代码 + 单元测试 + 集成测试

5. /review
   ↓ PR代码审查 (安全检查、代码质量、最佳实践)

6. /ship
   ↓ 创建PR、版本管理、自动发布流程

7. /document-release
   ↓ 发布前同步文档 (README、ARCHITECTURE、CLAUDE.md等)
```

**重要规则：**
- 任何功能开发**之前**，必须先完成计划并经过 `/plan-ceo-review` 和 `/plan-eng-review` 审核
- PR合并代码**之前**，必须使用 `/review` 进行代码审查
- 代码发布**之前**，必须使用 `/document-release` 更新文档
- 审核不通过时，根据反馈修改计划或代码，然后重新审核

## Design System

**所有视觉和 UI 决策必须参考 `DESIGN.md`。**

设计系统概述：
- **美学方向：** 编辑数据感 (Editorial Data-Driven)
- **配色：** 深色模式优先，主色 Indigo-600 (#4F46E5)，热力渐变（红→橙→绿）
- **字体：** Plus Jakarta Sans (标题) + Inter/Noto Sans SC (正文) + JetBrains Mono (数字)
- **间距：** 4px 基础单位，紧凑密度适合列表扫描
- **动效：** 有目的性 (150-300ms)，服务于理解而非装饰

在修改任何前端代码前，先阅读 `DESIGN.md` 确保符合设计规范。不要偏离设计系统，除非获得明确用户批准。
