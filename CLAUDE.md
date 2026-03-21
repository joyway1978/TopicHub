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
