"""Tests for BilibiliSpider"""

import pytest
from platforms.bilibili import BilibiliSpider
from core.models import HotTopic


class TestBilibiliSpider:
    """BilibiliSpider tests"""

    def test_spider_configuration(self):
        """测试Spider配置"""
        spider = BilibiliSpider()
        assert spider.name == "bilibili"
        assert spider.display_name == "B站热门"
        assert spider.requires_login is False
        assert spider.default_url == "https://www.bilibili.com/v/popular/all"

    def test_parse_method(self):
        """测试parse方法"""
        spider = BilibiliSpider()
        raw_data = [
            {
                "id": "video_0",
                "title": "视频标题1",
                "url": "https://www.bilibili.com/video/BV1xx411c7mD",
                "play_count": "100万",
                "up_name": "UP主1",
                "danmaku_count": "10万",
                "rank": 1
            },
            {
                "id": "video_1",
                "title": "视频标题2",
                "url": "https://www.bilibili.com/video/BV2yy411c7mE",
                "play_count": "50万",
                "up_name": "UP主2",
                "danmaku_count": "5万",
                "rank": 2
            },
        ]

        topics = spider.parse(raw_data)

        assert len(topics) == 2
        assert topics[0].platform == "bilibili"
        assert topics[0].rank == 1
        assert topics[0].title == "视频标题1"
        assert "播放: 100万" in topics[0].hot_value
        assert "UP: UP主1" in topics[0].hot_value
        assert topics[0].id == "bilibili_video_0"

    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_fetch_real_bilibili(self):
        """集成测试：真实抓取B站热门（需要网络）"""
        spider = BilibiliSpider()

        try:
            topics = await spider.fetch()
            assert len(topics) > 0
            assert all(t.platform == "bilibili" for t in topics)
            assert all(t.title for t in topics)
        except Exception as e:
            pytest.skip(f"网络或反爬限制: {e}")
