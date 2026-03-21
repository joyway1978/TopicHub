"""Playwright browser connection pool for resource management"""

import asyncio
import logging
from typing import Optional, List
from playwright.async_api import async_playwright, Browser, BrowserContext

logger = logging.getLogger(__name__)


class BrowserPool:
    """Playwright browser connection pool with concurrency control

    Manages browser contexts to limit concurrent instances and reduce resource usage.
    Each browser instance typically consumes 100-300MB memory.

    Usage:
        pool = BrowserPool(max_concurrent=2)
        await pool.init()

        context = await pool.acquire()
        try:
            page = await context.new_page()
            await page.goto("https://example.com")
        finally:
            await pool.release(context)

        await pool.close()
    """

    # Browser launch arguments to reduce resource usage
    BROWSER_ARGS = [
        "--disable-gpu",
        "--disable-dev-shm-usage",
        "--disable-setuid-sandbox",
        "--no-sandbox",
    ]

    DEFAULT_VIEWPORT = {"width": 1280, "height": 720}
    DEFAULT_USER_AGENT = (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )

    def __init__(self, max_concurrent: int = 2):
        """Initialize browser pool

        Args:
            max_concurrent: Maximum number of concurrent browser contexts
        """
        self.max_concurrent = max_concurrent
        self._semaphore: Optional[asyncio.Semaphore] = None
        self._playwright = None
        self._browser: Optional[Browser] = None
        self._initialized = False
        self._available_contexts: List[BrowserContext] = []
        self._in_use_contexts: set = set()
        self._lock = asyncio.Lock()

    async def init(self) -> None:
        """Initialize Playwright and browser instance"""
        if self._initialized:
            logger.warning("Browser pool already initialized")
            return

        logger.info(f"Initializing browser pool with max_concurrent={self.max_concurrent}")
        self._semaphore = asyncio.Semaphore(self.max_concurrent)
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(
            headless=True,
            args=self.BROWSER_ARGS
        )
        self._initialized = True
        logger.info("Browser pool initialized successfully")

    async def acquire(self) -> BrowserContext:
        """Acquire a browser context from the pool

        Waits until a context is available if max concurrent limit is reached.

        Returns:
            BrowserContext: A Playwright browser context

        Raises:
            RuntimeError: If pool is not initialized
        """
        if not self._initialized:
            raise RuntimeError("Browser pool not initialized. Call init() first.")

        # Wait for semaphore to ensure concurrency limit
        await self._semaphore.acquire()

        try:
            async with self._lock:
                # Try to reuse an available context
                if self._available_contexts:
                    context = self._available_contexts.pop()
                    self._in_use_contexts.add(context)
                    logger.debug(f"Reusing existing context. Available: {len(self._available_contexts)}, In use: {len(self._in_use_contexts)}")
                    return context

                # Create new context
                context = await self._browser.new_context(
                    viewport=self.DEFAULT_VIEWPORT,
                    user_agent=self.DEFAULT_USER_AGENT
                )
                self._in_use_contexts.add(context)
                logger.debug(f"Created new context. In use: {len(self._in_use_contexts)}")
                return context
        except Exception:
            # Release semaphore on error
            self._semaphore.release()
            raise

    async def release(self, context: BrowserContext) -> None:
        """Release a browser context back to the pool

        Args:
            context: The browser context to release

        Raises:
            RuntimeError: If context is not managed by this pool
        """
        if not self._initialized:
            raise RuntimeError("Browser pool not initialized")

        async with self._lock:
            if context not in self._in_use_contexts:
                raise RuntimeError("Context not managed by this pool or already released")

            self._in_use_contexts.remove(context)

            # Clear cookies and storage for privacy/security
            try:
                await context.clear_cookies()
            except Exception as e:
                logger.warning(f"Failed to clear cookies: {e}")

            # Keep context for reuse instead of closing
            self._available_contexts.append(context)
            logger.debug(f"Context released. Available: {len(self._available_contexts)}, In use: {len(self._in_use_contexts)}")

        # Release semaphore to allow next acquisition
        self._semaphore.release()

    async def close(self) -> None:
        """Close the browser pool and all contexts"""
        if not self._initialized:
            logger.warning("Browser pool not initialized, nothing to close")
            return

        logger.info("Closing browser pool")

        async with self._lock:
            # Close all available contexts
            for context in self._available_contexts:
                try:
                    await context.close()
                except Exception as e:
                    logger.warning(f"Error closing context: {e}")
            self._available_contexts.clear()

            # Close in-use contexts (should not happen in normal usage)
            if self._in_use_contexts:
                logger.warning(f"Closing {len(self._in_use_contexts)} contexts still in use")
                for context in list(self._in_use_contexts):
                    try:
                        await context.close()
                    except Exception as e:
                        logger.warning(f"Error closing in-use context: {e}")
                self._in_use_contexts.clear()

        # Close browser
        if self._browser:
            try:
                await self._browser.close()
                logger.debug("Browser closed")
            except Exception as e:
                logger.warning(f"Error closing browser: {e}")
            self._browser = None

        # Stop playwright
        if self._playwright:
            try:
                await self._playwright.stop()
                logger.debug("Playwright stopped")
            except Exception as e:
                logger.warning(f"Error stopping playwright: {e}")
            self._playwright = None

        self._initialized = False
        self._semaphore = None
        logger.info("Browser pool closed")

    @property
    def is_initialized(self) -> bool:
        """Check if pool is initialized"""
        return self._initialized

    @property
    def available_count(self) -> int:
        """Number of available contexts in pool"""
        return len(self._available_contexts)

    @property
    def in_use_count(self) -> int:
        """Number of contexts currently in use"""
        return len(self._in_use_contexts)


# Global singleton instance
_browser_pool: Optional[BrowserPool] = None
_pool_lock = asyncio.Lock()


async def get_browser_pool(max_concurrent: int = 2) -> BrowserPool:
    """Get or create the global browser pool singleton

    Args:
        max_concurrent: Maximum concurrent contexts (only used on first call)

    Returns:
        BrowserPool: The global browser pool instance
    """
    global _browser_pool

    async with _pool_lock:
        if _browser_pool is None:
            _browser_pool = BrowserPool(max_concurrent=max_concurrent)
            await _browser_pool.init()

    return _browser_pool


async def close_browser_pool() -> None:
    """Close the global browser pool singleton"""
    global _browser_pool

    async with _pool_lock:
        if _browser_pool is not None:
            await _browser_pool.close()
            _browser_pool = None
