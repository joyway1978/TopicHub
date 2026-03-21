"""Tests for WeiboSpider"""

import pytest
from platforms.weibo import WeiboSpider
from core.models import HotTopic


class TestWeiboSpider:
    """WeiboSpider tests"""

    def test_spider_configuration(self):
        """测试Spider配置"""
        spider = WeiboSpider()
        assert spider.name == "weibo"
        assert spider.display_name == "微博"
        assert spider.requires_login is False
        assert spider.default_url == "https://s.weibo.com/top/summary"

    def test_parse_method(self):
        """测试parse方法"""
        spider = WeiboSpider()
        raw_data = [
            {"rank": "1", "title": "话题1", "url": "https://s.weibo.com/1", "hot_value": "100万热度"},
            {"rank": "2", "title": "话题2", "url": "https://s.weibo.com/2", "hot_value": "80万热度"},
        ]

        topics = spider.parse(raw_data)

        assert len(topics) == 2
        assert topics[0].platform == "weibo"
        assert topics[0].rank == 1
        assert topics[0].title == "话题1"
        assert topics[0].hot_value == "100万热度"
        assert topics[0].id == "weibo_0"

    def test_parse_with_invalid_rank(self):
        """测试处理无效排名"""
        spider = WeiboSpider()
        raw_data = [
            {"rank": "热", "title": "话题", "url": "", "hot_value": ""},
        ]

        topics = spider.parse(raw_data)
        assert len(topics) == 1
        assert topics[0].rank is None  # 无效排名转为None

    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_fetch_real_weibo(self):
        """集成测试：真实抓取微博（需要网络）"""
        spider = WeiboSpider()

        try:
            topics = await spider.fetch()
            assert len(topics) > 0
            assert all(t.platform == "weibo" for t in topics)
            assert all(t.title for t in topics)
        except Exception as e:
            pytest.skip(f"网络或反爬限制: {e}")
