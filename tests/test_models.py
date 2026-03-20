"""Tests for core data models."""
import pytest
from datetime import datetime
from core.models import HotTopic, FetchResult


class TestHotTopic:
    """Tests for HotTopic dataclass."""

    def test_create_basic(self):
        """Test basic HotTopic instance creation."""
        topic = HotTopic(
            id="weibo_123",
            platform="weibo",
            title="Test Topic"
        )
        assert topic.id == "weibo_123"
        assert topic.platform == "weibo"
        assert topic.title == "Test Topic"
        assert topic.rank is None
        assert topic.hot_value is None
        assert topic.url is None
        assert topic.category is None
        assert isinstance(topic.created_at, datetime)
        assert topic.extra == {}

    def test_to_dict(self):
        """Test converting HotTopic to dictionary with datetime serialization."""
        created_at = datetime(2024, 1, 15, 10, 30, 0)
        topic = HotTopic(
            id="weibo_456",
            platform="weibo",
            title="Another Topic",
            rank=1,
            hot_value="500万",
            url="https://weibo.com/123",
            category="social",
            created_at=created_at,
            extra={"author": "test_user"}
        )
        result = topic.to_dict()
        
        assert result["id"] == "weibo_456"
        assert result["platform"] == "weibo"
        assert result["title"] == "Another Topic"
        assert result["rank"] == 1
        assert result["hot_value"] == "500万"
        assert result["url"] == "https://weibo.com/123"
        assert result["category"] == "social"
        assert result["created_at"] == "2024-01-15T10:30:00"
        assert result["extra"] == {"author": "test_user"}

    def test_from_dict(self):
        """Test creating HotTopic from dictionary with datetime parsing."""
        data = {
            "id": "zhihu_789",
            "platform": "zhihu",
            "title": "Zhihu Question",
            "rank": 5,
            "hot_value": "1000万",
            "url": "https://zhihu.com/question/789",
            "category": "tech",
            "created_at": "2024-03-20T14:45:30",
            "extra": {"answers": 100}
        }
        topic = HotTopic.from_dict(data)
        
        assert topic.id == "zhihu_789"
        assert topic.platform == "zhihu"
        assert topic.title == "Zhihu Question"
        assert topic.rank == 5
        assert topic.hot_value == "1000万"
        assert topic.url == "https://zhihu.com/question/789"
        assert topic.category == "tech"
        assert topic.created_at == datetime(2024, 3, 20, 14, 45, 30)
        assert topic.extra == {"answers": 100}

    def test_db_roundtrip(self):
        """Test database serialization roundtrip."""
        created_at = datetime(2024, 6, 1, 8, 0, 0)
        original = HotTopic(
            id="bilibili_999",
            platform="bilibili",
            title="Bilibili Video",
            rank=3,
            hot_value="200万",
            url="https://bilibili.com/video/999",
            category="anime",
            created_at=created_at,
            extra={"views": 10000, "likes": 500}
        )
        
        # Convert to database tuple
        db_tuple = original.to_db_tuple()
        
        # Verify tuple structure
        assert db_tuple[0] == "bilibili_999"
        assert db_tuple[1] == "bilibili"
        assert db_tuple[2] == 3
        assert db_tuple[3] == "Bilibili Video"
        assert db_tuple[4] == "200万"
        assert db_tuple[5] == "https://bilibili.com/video/999"
        assert db_tuple[6] == "anime"
        assert db_tuple[7] == "2024-06-01T08:00:00"
        assert '"views": 10000' in db_tuple[8]
        assert '"likes": 500' in db_tuple[8]
        
        # Convert back from database row
        restored = HotTopic.from_db_row(db_tuple)
        
        assert restored.id == original.id
        assert restored.platform == original.platform
        assert restored.title == original.title
        assert restored.rank == original.rank
        assert restored.hot_value == original.hot_value
        assert restored.url == original.url
        assert restored.category == original.category
        assert restored.created_at == original.created_at
        assert restored.extra == original.extra


class TestFetchResult:
    """Tests for FetchResult dataclass."""

    def test_fetch_result_success(self):
        """Test FetchResult success property."""
        # Test successful result
        result_success = FetchResult(
            platform="weibo",
            topics=[],
            count=0,
            error=None
        )
        assert result_success.success is True
        
        # Test failed result
        result_failed = FetchResult(
            platform="weibo",
            topics=[],
            count=0,
            error="Connection timeout"
        )
        assert result_failed.success is False
