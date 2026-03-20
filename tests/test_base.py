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

class TestBaseSpiderSync:
    """BaseSpider synchronous tests"""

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
