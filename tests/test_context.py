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
