"""Tests for StorageManager"""

import pytest
import json
import csv
from core.storage import StorageManager
from core.models import HotTopic


class TestStorageManager:
    """StorageManager tests"""

    @pytest.fixture
    def storage(self, tmp_path):
        """创建临时存储管理器"""
        db_path = tmp_path / "test.db"
        return StorageManager(str(db_path))

    @pytest.fixture
    def sample_topics(self):
        """示例话题列表"""
        return [
            HotTopic(
                id="weibo_1",
                platform="weibo",
                rank=1,
                title="测试话题1",
                hot_value="100万热度",
                url="https://s.weibo.com/weibo?q=test1"
            ),
            HotTopic(
                id="weibo_2",
                platform="weibo",
                rank=2,
                title="测试话题2",
                hot_value="80万热度",
                url="https://s.weibo.com/weibo?q=test2"
            ),
        ]

    def test_init_creates_db(self, tmp_path):
        """初始化创建数据库文件"""
        db_path = tmp_path / "data" / "topics.db"
        storage = StorageManager(str(db_path))
        assert db_path.exists()

    def test_save_to_json(self, storage, sample_topics, tmp_path):
        """保存到JSON文件"""
        json_path = tmp_path / "test.json"
        result = storage.save_to_json(sample_topics, str(json_path))
        assert result is True
        assert json_path.exists()

        # 验证内容
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        assert data['count'] == 2
        assert len(data['topics']) == 2
        assert data['topics'][0]['title'] == "测试话题1"

    def test_save_to_csv(self, storage, sample_topics, tmp_path):
        """保存到CSV文件"""
        csv_path = tmp_path / "test.csv"
        result = storage.save_to_csv(sample_topics, str(csv_path))
        assert result is True
        assert csv_path.exists()

        # 验证内容
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            rows = list(reader)
        assert len(rows) == 3  # header + 2 data rows
        assert rows[0] == ['rank', 'title', 'hot_value', 'url', 'platform', 'category']

    def test_save_to_db(self, storage, sample_topics):
        """保存到数据库"""
        inserted = storage.save_to_db(sample_topics)
        assert inserted == 2

        # 验证可以查询（按时间倒序，最新插入的在前面）
        recent = storage.query_recent(limit=10)
        assert len(recent) == 2
        titles = [t.title for t in recent]
        assert "测试话题1" in titles
        assert "测试话题2" in titles

    def test_query_recent_by_platform(self, storage, sample_topics):
        """按平台查询最近话题"""
        storage.save_to_db(sample_topics)

        # 添加小红书话题
        xhs_topic = HotTopic(
            id="xiaohongshu_1",
            platform="xiaohongshu",
            rank=None,
            title="小红书测试",
            hot_value="10万赞"
        )
        storage.save_to_db([xhs_topic])

        # 查询微博话题
        weibo_topics = storage.query_recent(platform="weibo", limit=10)
        assert len(weibo_topics) == 2
        assert all(t.platform == "weibo" for t in weibo_topics)

    def test_duplicate_insert(self, storage, sample_topics):
        """重复插入应跳过"""
        inserted1 = storage.save_to_db(sample_topics)
        assert inserted1 == 2

        # 再次插入相同数据
        inserted2 = storage.save_to_db(sample_topics)
        assert inserted2 == 0  # 重复，未插入

        # 验证总数
        recent = storage.query_recent(limit=10)
        assert len(recent) == 2
