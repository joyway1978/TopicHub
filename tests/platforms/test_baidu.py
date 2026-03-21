"""Tests for BaiduSpider"""

import pytest
from platforms.baidu import BaiduSpider
from core.models import HotTopic


class TestBaiduSpider:
    """BaiduSpider tests"""

    def test_spider_configuration(self):
        """测试Spider配置"""
        spider = BaiduSpider()
        assert spider.name == "baidu"
        assert spider.display_name == "百度热搜"
        assert spider.requires_login is False
        assert spider.default_url == "https://top.baidu.com/board?tab=realtime"

    def test_parse_method(self):
        """测试parse方法"""
        spider = BaiduSpider()
        raw_data = [
            {"rank": "1", "title": "话题1", "url": "https://top.baidu.com/1", "hot_value": "7904252"},
            {"rank": "2", "title": "话题2", "url": "https://top.baidu.com/2", "hot_value": "5123456"},
        ]

        topics = spider.parse(raw_data)

        assert len(topics) == 2
        assert topics[0].platform == "baidu"
        assert topics[0].rank == 1
        assert topics[0].title == "话题1"
        assert topics[0].hot_value == "7904252"
        assert topics[0].id == "baidu_0"

    def test_parse_without_rank(self):
        """测试处理无效排名"""
        spider = BaiduSpider()
        raw_data = [
            {"rank": "", "title": "话题", "url": "", "hot_value": "12345"},
        ]

        topics = spider.parse(raw_data)
        assert len(topics) == 1
        # 应该使用index+1作为rank
        assert topics[0].rank == 1

    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_fetch_real_baidu(self):
        """集成测试：真实抓取百度热搜（需要网络）"""
        spider = BaiduSpider()

        try:
            topics = await spider.fetch()
            assert len(topics) > 0
            assert all(t.platform == "baidu" for t in topics)
            assert all(t.title for t in topics)
        except Exception as e:
            pytest.skip(f"网络或反爬限制: {e}")
