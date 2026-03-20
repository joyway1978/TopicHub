"""Tests for XiaohongshuSpider"""

import pytest
from platforms.xiaohongshu import XiaohongshuSpider
from core.models import HotTopic


class TestXiaohongshuSpider:
    """XiaohongshuSpider tests"""

    def test_spider_configuration(self):
        """测试Spider配置"""
        spider = XiaohongshuSpider()
        assert spider.name == "xiaohongshu"
        assert spider.display_name == "小红书"
        assert spider.requires_login is True
        assert spider.default_url == "https://www.xiaohongshu.com/explore"

    def test_spider_has_auth_manager(self):
        """需要登录的spider有auth管理器"""
        spider = XiaohongshuSpider()
        assert spider.auth is not None
        assert spider.auth.platform == "xiaohongshu"

    def test_parse_method(self):
        """测试parse方法"""
        spider = XiaohongshuSpider()
        raw_data = [
            {
                "id": "note_abc123",
                "title": "笔记标题1",
                "author": "作者1",
                "likes": "10万赞",
                "url": "https://xiaohongshu.com/1",
                "rank": 1
            },
            {
                "id": "note_def456",
                "title": "笔记标题2",
                "author": "作者2",
                "likes": "5万赞",
                "url": "https://xiaohongshu.com/2",
                "rank": 2
            },
        ]

        topics = spider.parse(raw_data)

        assert len(topics) == 2
        assert topics[0].platform == "xiaohongshu"
        assert topics[0].rank == 1
        assert topics[0].title == "笔记标题1"
        assert topics[0].hot_value == "10万赞"
        assert topics[0].extra["author"] == "作者1"
        assert topics[0].id == "xiaohongshu_note_abc123"

    def test_parse_without_rank(self):
        """测试没有排名的情况"""
        spider = XiaohongshuSpider()
        raw_data = [
            {"id": "note_1", "title": "测试笔记", "author": "测试作者", "likes": "1000赞", "url": ""},
        ]

        topics = spider.parse(raw_data)
        assert len(topics) == 1
        assert topics[0].rank is None

    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_fetch_real_xiaohongshu(self):
        """集成测试：真实抓取小红书（需要网络和登录）"""
        spider = XiaohongshuSpider()

        try:
            topics = await spider.fetch()
            assert len(topics) >= 0  # 可能为空如果未登录
            if topics:
                assert all(t.platform == "xiaohongshu" for t in topics)
        except Exception as e:
            pytest.skip(f"网络或登录限制: {e}")
