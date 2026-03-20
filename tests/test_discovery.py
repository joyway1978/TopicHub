"""Tests for platform discovery"""

import pytest
from platforms.discovery import discover_spiders, get_spider_class, list_platforms
from platforms.weibo import WeiboSpider


class TestDiscovery:
    """Platform discovery tests"""

    def test_discover_spiders(self):
        """测试自动发现"""
        spiders = discover_spiders()

        assert "weibo" in spiders
        assert "xiaohongshu" in spiders
        assert spiders["weibo"] == WeiboSpider

    def test_get_spider_class(self):
        """测试获取指定爬虫类"""
        spider_class = get_spider_class("weibo")
        assert spider_class == WeiboSpider

    def test_get_spider_class_unknown(self):
        """测试获取不存在的平台"""
        with pytest.raises(ValueError) as exc_info:
            get_spider_class("unknown")

        assert "weibo" in str(exc_info.value)

    def test_list_platforms(self):
        """测试列出平台"""
        platforms = list_platforms()

        assert "weibo" in platforms
        assert platforms["weibo"] == "微博"
        assert "xiaohongshu" in platforms
