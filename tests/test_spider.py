"""
微博热搜抓取器单元测试
"""

import pytest
import json
import csv
import os
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from weibo_hot_spider import (
    HotTopic, WeiboHotSpider, PlaywrightContext, ERROR_MESSAGES
)


class TestHotTopic:
    """HotTopic 数据类测试"""

    def test_from_dict_complete(self):
        """测试从完整字典创建"""
        data = {
            'rank': '1',
            'title': '测试话题',
            'url': 'https://s.weibo.com/test',
            'hot_value': '123万热度'
        }
        topic = HotTopic.from_dict(data)
        assert topic.rank == '1'
        assert topic.title == '测试话题'
        assert topic.url == 'https://s.weibo.com/test'
        assert topic.hot_value == '123万热度'

    def test_from_dict_partial(self):
        """测试从不完整字典创建（使用默认值）"""
        data = {'title': '只有标题'}
        topic = HotTopic.from_dict(data)
        assert topic.rank == '-'
        assert topic.title == '只有标题'
        assert topic.url == ''
        assert topic.hot_value == ''


class TestWeiboHotSpider:
    """WeiboHotSpider 测试"""

    def test_init_default(self):
        """测试默认初始化"""
        spider = WeiboHotSpider()
        assert spider.headless is True
        assert spider.timeout == 60000
        assert spider.max_retries == 1

    def test_init_custom(self):
        """测试自定义初始化"""
        spider = WeiboHotSpider(headless=False, timeout=30000, max_retries=3)
        assert spider.headless is False
        assert spider.timeout == 30000
        assert spider.max_retries == 3


class TestSaveFunctions:
    """保存功能测试"""

    @pytest.fixture
    def sample_topics(self):
        """示例话题数据"""
        return [
            HotTopic(rank='1', title='话题一', url='https://s.weibo.com/1', hot_value='100万'),
            HotTopic(rank='2', title='话题二', url='https://s.weibo.com/2', hot_value='90万'),
        ]

    @pytest.fixture
    def temp_dir(self, tmp_path):
        """临时目录"""
        return tmp_path

    def test_save_to_json(self, sample_topics, temp_dir):
        """测试 JSON 保存"""
        spider = WeiboHotSpider()
        filepath = temp_dir / 'test.json'

        spider.save_to_json(sample_topics, str(filepath))

        assert filepath.exists()
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)

        assert 'fetch_time' in data
        assert data['count'] == 2
        assert len(data['topics']) == 2
        assert data['topics'][0]['title'] == '话题一'

    def test_save_to_csv(self, sample_topics, temp_dir):
        """测试 CSV 保存"""
        spider = WeiboHotSpider()
        filepath = temp_dir / 'test.csv'

        spider.save_to_csv(sample_topics, str(filepath))

        assert filepath.exists()
        with open(filepath, 'r', encoding='utf-8-sig', newline='') as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        assert len(rows) == 2
        assert rows[0]['title'] == '话题一'
        assert rows[1]['rank'] == '2'

    def test_save_empty_topics(self, temp_dir, capsys):
        """测试保存空列表"""
        spider = WeiboHotSpider()
        filepath = temp_dir / 'empty.csv'

        spider.save_to_csv([], str(filepath))

        # 应该打印警告但不出错
        captured = capsys.readouterr()
        assert '没有数据可保存' in captured.err


class TestPrintFunctions:
    """打印功能测试"""

    @pytest.fixture
    def sample_topics(self):
        """示例话题数据"""
        return [
            HotTopic(rank='1', title='第一名', url='https://s.weibo.com/1', hot_value='100万'),
            HotTopic(rank='2', title='第二名', url='https://s.weibo.com/2', hot_value='90万'),
            HotTopic(rank='3', title='第三名', url='https://s.weibo.com/3', hot_value='80万'),
        ]

    def test_print_all_topics(self, sample_topics, capsys):
        """测试打印所有话题"""
        spider = WeiboHotSpider()
        spider.print_topics(sample_topics)

        captured = capsys.readouterr()
        output = captured.out

        assert '微博实时热搜榜' in output
        assert '第一名' in output
        assert '第二名' in output
        assert '第三名' in output
        assert '共获取 3 条热搜话题' in output

    def test_print_with_limit(self, sample_topics, capsys):
        """测试限制打印数量"""
        spider = WeiboHotSpider()
        spider.print_topics(sample_topics, limit=2)

        captured = capsys.readouterr()
        output = captured.out

        assert '第一名' in output
        assert '第二名' in output
        assert '还有 1 条话题' in output

    def test_print_empty_topics(self, capsys):
        """测试打印空列表"""
        spider = WeiboHotSpider()
        spider.print_topics([])

        captured = capsys.readouterr()
        assert captured.out == ''  # 不输出到 stdout
        assert '未获取到任何热搜话题' in captured.err


class TestErrorMessages:
    """错误消息测试"""

    def test_error_messages_structure(self):
        """测试错误消息字典结构"""
        required_keys = ['playwright_not_installed', 'fetch_failed', 'no_topics', 'solutions']
        for key in required_keys:
            assert key in ERROR_MESSAGES

    def test_fetch_failed_formatting(self):
        """测试错误消息格式化"""
        error_msg = ERROR_MESSAGES['fetch_failed'].format(error='网络超时')
        assert '网络超时' in error_msg
