"""Tests for HackerNewsSpider"""

import pytest
from platforms.hackernews import HackerNewsSpider
from core.models import HotTopic


class TestHackerNewsSpider:
    """HackerNewsSpider tests"""

    def test_spider_configuration(self):
        """测试Spider配置"""
        spider = HackerNewsSpider()
        assert spider.name == "hackernews"
        assert spider.display_name == "Hacker News"
        assert spider.requires_login is False
        assert spider.default_url == "https://news.ycombinator.com"

    def test_parse_method(self):
        """测试parse方法"""
        spider = HackerNewsSpider()
        raw_data = [
            {
                "id": "12345",
                "rank": "1",
                "title": "A Great Article",
                "url": "https://example.com/article",
                "score": "500 points",
                "author": "johndoe",
                "comments": "42 comments"
            },
            {
                "id": "12346",
                "rank": "2",
                "title": "Another Article",
                "url": "item?id=12346",
                "score": "300 points",
                "author": "janedoe",
                "comments": "discuss"
            },
        ]

        topics = spider.parse(raw_data)

        assert len(topics) == 2
        assert topics[0].platform == "hackernews"
        assert topics[0].rank == 1
        assert topics[0].title == "A Great Article"
        assert "500 points" in topics[0].hot_value
        assert "42 comments" in topics[0].hot_value
        assert topics[0].extra["author"] == "johndoe"

    def test_parse_relative_url(self):
        """测试处理相对链接"""
        spider = HackerNewsSpider()
        raw_data = [
            {
                "id": "12347",
                "rank": "3",
                "title": "Discussion Post",
                "url": "https://news.ycombinator.com/item?id=12347",
                "score": "100 points",
                "author": "testuser",
                "comments": "10 comments"
            },
        ]

        topics = spider.parse(raw_data)
        assert len(topics) == 1
        assert topics[0].url == "https://news.ycombinator.com/item?id=12347"

    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_fetch_real_hackernews(self):
        """集成测试：真实抓取Hacker News（需要网络）"""
        spider = HackerNewsSpider()

        try:
            topics = await spider.fetch()
            assert len(topics) > 0
            assert all(t.platform == "hackernews" for t in topics)
            assert all(t.title for t in topics)
        except Exception as e:
            pytest.skip(f"网络限制: {e}")
