"""Tests for BrowserPool"""

import pytest
import asyncio
from core.browser_pool import BrowserPool, get_browser_pool, close_browser_pool


@pytest.mark.asyncio
@pytest.mark.integration
class TestBrowserPool:
    """BrowserPool integration tests"""

    async def test_init(self):
        """Test pool initialization"""
        pool = BrowserPool(max_concurrent=2)
        assert not pool.is_initialized

        await pool.init()
        assert pool.is_initialized
        assert pool.available_count == 0
        assert pool.in_use_count == 0

        await pool.close()
        assert not pool.is_initialized

    async def test_acquire_release(self):
        """Test acquiring and releasing contexts"""
        pool = BrowserPool(max_concurrent=2)
        await pool.init()

        # Acquire a context
        context = await pool.acquire()
        assert context is not None
        assert pool.in_use_count == 1
        assert pool.available_count == 0

        # Release the context
        await pool.release(context)
        assert pool.in_use_count == 0
        assert pool.available_count == 1

        await pool.close()

    async def test_context_reuse(self):
        """Test that released contexts are reused"""
        pool = BrowserPool(max_concurrent=2)
        await pool.init()

        # Acquire and release
        context1 = await pool.acquire()
        await pool.release(context1)

        # Acquire again - should reuse
        context2 = await pool.acquire()
        assert context1 == context2  # Same context object
        assert pool.in_use_count == 1
        assert pool.available_count == 0

        await pool.release(context2)
        await pool.close()

    async def test_concurrent_limit(self):
        """Test that concurrent limit is enforced via semaphore"""
        pool = BrowserPool(max_concurrent=1)
        await pool.init()

        # Acquire the only available slot
        context = await pool.acquire()
        assert pool.in_use_count == 1

        # Try to acquire another - should block
        acquired = False

        async def try_acquire():
            nonlocal acquired
            ctx = await pool.acquire()
            acquired = True
            await pool.release(ctx)

        # Start acquisition attempt in background
        task = asyncio.create_task(try_acquire())

        # Give it time to start waiting
        await asyncio.sleep(0.1)
        assert not acquired  # Should be blocked

        # Release the first context
        await pool.release(context)

        # Now the second acquisition should complete
        await asyncio.wait_for(task, timeout=2.0)
        assert acquired

        await pool.close()

    async def test_release_invalid_context(self):
        """Test releasing a context not managed by the pool"""
        pool = BrowserPool(max_concurrent=1)
        await pool.init()

        # Create a context outside the pool
        other_pool = BrowserPool(max_concurrent=1)
        await other_pool.init()
        other_context = await other_pool.acquire()

        # Try to release it to the first pool
        with pytest.raises(RuntimeError, match="Context not managed by this pool"):
            await pool.release(other_context)

        await other_pool.release(other_context)
        await other_pool.close()
        await pool.close()

    async def test_acquire_before_init(self):
        """Test acquiring before initialization raises error"""
        pool = BrowserPool(max_concurrent=1)

        with pytest.raises(RuntimeError, match="Browser pool not initialized"):
            await pool.acquire()

    async def test_release_before_init(self):
        """Test releasing before initialization raises error"""
        pool = BrowserPool(max_concurrent=1)

        with pytest.raises(RuntimeError, match="Browser pool not initialized"):
            # Create a mock context (won't actually be used)
            await pool.release(None)

    async def test_multiple_contexts(self):
        """Test managing multiple contexts"""
        pool = BrowserPool(max_concurrent=3)
        await pool.init()

        # Acquire multiple contexts
        contexts = []
        for i in range(3):
            ctx = await pool.acquire()
            contexts.append(ctx)

        assert pool.in_use_count == 3
        assert pool.available_count == 0

        # Release all
        for ctx in contexts:
            await pool.release(ctx)

        assert pool.in_use_count == 0
        assert pool.available_count == 3

        await pool.close()

    async def test_browser_args_configuration(self):
        """Test browser args are correctly configured"""
        pool = BrowserPool(max_concurrent=1)

        # Verify args contain resource-saving options
        assert "--disable-gpu" in pool.BROWSER_ARGS
        assert "--no-sandbox" in pool.BROWSER_ARGS
        assert "--disable-dev-shm-usage" in pool.BROWSER_ARGS
        assert "--disable-setuid-sandbox" in pool.BROWSER_ARGS

    async def test_viewport_configuration(self):
        """Test default viewport configuration"""
        pool = BrowserPool(max_concurrent=1)
        assert pool.DEFAULT_VIEWPORT["width"] == 1280
        assert pool.DEFAULT_VIEWPORT["height"] == 720


@pytest.mark.asyncio
@pytest.mark.integration
class TestBrowserPoolSingleton:
    """Tests for global browser pool singleton"""

    @pytest.fixture(autouse=True)
    async def cleanup_pool(self):
        """Ensure pool is closed before and after each test"""
        await close_browser_pool()
        yield
        await close_browser_pool()

    async def test_get_browser_pool_singleton(self):
        """Test that get_browser_pool returns same instance"""
        pool1 = await get_browser_pool(max_concurrent=2)
        pool2 = await get_browser_pool(max_concurrent=2)

        assert pool1 is pool2
        assert pool1.is_initialized

        await close_browser_pool()

    async def test_close_browser_pool(self):
        """Test closing the global pool"""
        pool = await get_browser_pool(max_concurrent=1)
        assert pool.is_initialized

        await close_browser_pool()
        assert not pool.is_initialized

        # Getting pool again should create new instance
        new_pool = await get_browser_pool(max_concurrent=1)
        assert new_pool.is_initialized
        assert new_pool is not pool

        await close_browser_pool()

    async def test_context_page_creation(self):
        """Test that acquired context can create pages"""
        pool = await get_browser_pool(max_concurrent=1)
        context = await pool.acquire()

        try:
            page = await context.new_page()
            assert page is not None

            # Test navigation
            await page.goto("about:blank")
            assert page.url == "about:blank"

            await page.close()
        finally:
            await pool.release(context)

        await close_browser_pool()

    async def test_concurrent_access_with_singleton(self):
        """Test concurrent access using singleton pool"""
        await close_browser_pool()

        pool = await get_browser_pool(max_concurrent=2)
        results = []

        async def worker(worker_id):
            context = await pool.acquire()
            try:
                page = await context.new_page()
                await page.goto("about:blank")
                results.append(worker_id)
                await page.close()
            finally:
                await pool.release(context)

        # Run 4 workers with max_concurrent=2
        await asyncio.gather(
            worker(1), worker(2), worker(3), worker(4)
        )

        assert len(results) == 4
        assert set(results) == {1, 2, 3, 4}

        await close_browser_pool()
