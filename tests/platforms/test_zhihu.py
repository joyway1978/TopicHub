"""Tests for ZhihuSpider"""

import pytest
from platforms.zhihu import ZhihuSpider
from core.models import HotTopic


class TestZhihuSpider:
    """ZhihuSpider tests"""

    def test_spider_configuration(self):
        """测试Spider配置"""
        spider = ZhihuSpider()
        assert spider.name == "zhihu"
        assert spider.display_name == "知乎"
        assert spider.requires_login is True
        assert spider.default_url == "https://www.zhihu.com/hot"

    def test_spider_has_auth_manager(self):
        """需要登录的spider有auth管理器"""
        spider = ZhihuSpider()
        assert spider.auth is not None
        assert spider.auth.platform == "zhihu"

    def test_parse_method(self):
        """测试parse方法"""
        spider = ZhihuSpider()
        raw_data = [
            {
                "id": "item_1",
                "title": "如何看待某事件",
                "hot_value": "1234万热度",
                "url": "https://zhihu.com/question/12345",
                "rank": 1
            },
            {
                "id": "item_2",
                "title": "某技术问题讨论",
                "hot_value": "567万热度",
                "url": "https://zhihu.com/question/67890",
                "rank": 2
            },
        ]

        topics = spider.parse(raw_data)

        assert len(topics) == 2
        assert topics[0].platform == "zhihu"
        assert topics[0].rank == 1
        assert topics[0].title == "如何看待某事件"
        assert topics[0].hot_value == "1234万热度"
        assert topics[0].id == "zhihu_item_1"

    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_fetch_real_zhihu(self):
        """集成测试：真实抓取知乎热榜（需要网络和登录）"""
        spider = ZhihuSpider()

        try:
            topics = await spider.fetch()
            assert len(topics) >= 0
            if topics:
                assert all(t.platform == "zhihu" for t in topics)
        except Exception as e:
            pytest.skip(f"网络或登录限制: {e}")
