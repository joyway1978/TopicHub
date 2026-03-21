"""Tests for core data models including SQLAlchemy models."""
import pytest
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from core.models import HotTopic, FetchResult, Platform, Topic, Base
from core.database import init_engine, init_db, get_session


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


class TestSQLAlchemyModels:
    """Tests for SQLAlchemy ORM models."""

    @pytest.fixture(scope="function")
    def engine(self):
        """Create an in-memory SQLite engine for testing."""
        engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(bind=engine)
        yield engine
        Base.metadata.drop_all(bind=engine)

    @pytest.fixture(scope="function")
    def session(self, engine):
        """Create a new session for each test."""
        Session = sessionmaker(bind=engine)
        session = Session()
        yield session
        session.close()

    def test_platform_model_creation(self, session):
        """Test Platform model creation and basic attributes."""
        platform = Platform(
            name="weibo",
            display_name="微博",
            description="Chinese microblogging platform",
            is_active=True,
            requires_auth=False,
            spider_class="WeiboSpider",
            spider_config={"timeout": 30, "retry": 3},
            fetch_interval_minutes=30
        )
        session.add(platform)
        session.commit()

        # Verify platform was created
        assert platform.id is not None
        assert platform.name == "weibo"
        assert platform.display_name == "微博"
        assert platform.description == "Chinese microblogging platform"
        assert platform.is_active is True
        assert platform.requires_auth is False
        assert platform.spider_class == "WeiboSpider"
        assert platform.spider_config == {"timeout": 30, "retry": 3}
        assert platform.fetch_interval_minutes == 30
        assert isinstance(platform.created_at, datetime)
        assert isinstance(platform.updated_at, datetime)

    def test_platform_unique_constraint(self, session):
        """Test Platform name unique constraint."""
        platform1 = Platform(
            name="weibo",
            display_name="微博",
            spider_class="WeiboSpider"
        )
        session.add(platform1)
        session.commit()

        # Attempt to add another platform with the same name
        platform2 = Platform(
            name="weibo",
            display_name="Weibo",
            spider_class="AnotherSpider"
        )
        session.add(platform2)

        with pytest.raises(Exception):  # IntegrityError
            session.commit()

    def test_topic_model_creation(self, session):
        """Test Topic model creation and basic attributes."""
        # First create a platform
        platform = Platform(
            name="weibo",
            display_name="微博",
            spider_class="WeiboSpider"
        )
        session.add(platform)
        session.commit()

        # Create a topic
        topic = Topic(
            platform_id=platform.id,
            external_id="weibo_12345",
            title="Test Hot Topic",
            rank=1,
            hot_value="500万",
            url="https://weibo.com/12345",
            category="social",
            extra_data={"author": "test_user", "views": 10000},
            fetch_time=datetime.now()
        )
        session.add(topic)
        session.commit()

        # Verify topic was created
        assert topic.id is not None
        assert topic.platform_id == platform.id
        assert topic.external_id == "weibo_12345"
        assert topic.title == "Test Hot Topic"
        assert topic.rank == 1
        assert topic.hot_value == "500万"
        assert topic.url == "https://weibo.com/12345"
        assert topic.category == "social"
        assert topic.extra_data == {"author": "test_user", "views": 10000}
        assert isinstance(topic.fetch_time, datetime)

    def test_platform_topic_relationship(self, session):
        """Test foreign key relationship between Platform and Topic."""
        # Create platform
        platform = Platform(
            name="zhihu",
            display_name="知乎",
            spider_class="ZhihuSpider"
        )
        session.add(platform)
        session.commit()

        # Create multiple topics
        topics = [
            Topic(
                platform_id=platform.id,
                external_id=f"zhihu_{i}",
                title=f"Question {i}",
                rank=i,
                hot_value=f"{i * 100}万",
                fetch_time=datetime.now()
            )
            for i in range(1, 4)
        ]
        session.add_all(topics)
        session.commit()

        # Refresh platform to load topics relationship
        session.refresh(platform)

        # Verify relationship
        assert len(platform.topics) == 3
        assert all(t.platform_id == platform.id for t in platform.topics)

        # Verify reverse relationship
        for topic in topics:
            session.refresh(topic)
            assert topic.platform.id == platform.id
            assert topic.platform.name == "zhihu"

    def test_topic_to_hot_topic_conversion(self, session):
        """Test Topic.to_hot_topic() method for backward compatibility."""
        platform = Platform(
            name="xiaohongshu",
            display_name="小红书",
            spider_class="XiaohongshuSpider"
        )
        session.add(platform)
        session.commit()

        topic = Topic(
            platform_id=platform.id,
            external_id="xhs_999",
            title="Test Post",
            rank=5,
            hot_value="10万",
            url="https://xiaohongshu.com/post/999",
            category="lifestyle",
            extra_data={"likes": 5000, "comments": 200},
            fetch_time=datetime(2024, 1, 15, 10, 30, 0)
        )
        session.add(topic)
        session.commit()

        # Refresh to load relationship
        session.refresh(topic)
        session.refresh(platform)

        # Convert to HotTopic
        hot_topic = topic.to_hot_topic()

        assert isinstance(hot_topic, HotTopic)
        assert hot_topic.id == "xhs_999"
        assert hot_topic.platform == "xiaohongshu"
        assert hot_topic.title == "Test Post"
        assert hot_topic.rank == 5
        assert hot_topic.hot_value == "10万"
        assert hot_topic.url == "https://xiaohongshu.com/post/999"
        assert hot_topic.category == "lifestyle"
        assert hot_topic.extra == {"likes": 5000, "comments": 200}
        assert hot_topic.created_at == datetime(2024, 1, 15, 10, 30, 0)

    def test_platform_crud_operations(self, session):
        """Test Platform CRUD operations."""
        # Create
        platform = Platform(
            name="github",
            display_name="GitHub",
            spider_class="GitHubSpider"
        )
        session.add(platform)
        session.commit()

        platform_id = platform.id

        # Read
        fetched = session.query(Platform).filter_by(name="github").first()
        assert fetched is not None
        assert fetched.display_name == "GitHub"

        # Update
        fetched.display_name = "GitHub Trending"
        fetched.is_active = False
        session.commit()

        # Verify update
        updated = session.query(Platform).filter_by(id=platform_id).first()
        assert updated.display_name == "GitHub Trending"
        assert updated.is_active is False

        # Delete
        session.delete(updated)
        session.commit()

        # Verify deletion
        deleted = session.query(Platform).filter_by(id=platform_id).first()
        assert deleted is None

    def test_topic_crud_operations(self, session):
        """Test Topic CRUD operations."""
        # Setup platform
        platform = Platform(
            name="hackernews",
            display_name="Hacker News",
            spider_class="HackerNewsSpider"
        )
        session.add(platform)
        session.commit()

        # Create
        topic = Topic(
            platform_id=platform.id,
            external_id="hn_123",
            title="Show HN: Test Project",
            rank=1,
            hot_value="500 points",
            fetch_time=datetime.now()
        )
        session.add(topic)
        session.commit()

        topic_id = topic.id

        # Read
        fetched = session.query(Topic).filter_by(external_id="hn_123").first()
        assert fetched is not None
        assert fetched.title == "Show HN: Test Project"

        # Update
        fetched.rank = 2
        fetched.hot_value = "600 points"
        session.commit()

        # Verify update
        updated = session.query(Topic).filter_by(id=topic_id).first()
        assert updated.rank == 2
        assert updated.hot_value == "600 points"

        # Delete
        session.delete(updated)
        session.commit()

        # Verify deletion
        deleted = session.query(Topic).filter_by(id=topic_id).first()
        assert deleted is None

    def test_platform_indexes(self, engine):
        """Test that Platform indexes are created."""
        from sqlalchemy import inspect
        inspector = inspect(engine)

        indexes = inspector.get_indexes("platforms")
        index_names = [idx["name"] for idx in indexes]

        # Check for the unique index on name
        assert any("name" in name for name in index_names)

    def test_topic_indexes(self, engine):
        """Test that Topic indexes are created."""
        from sqlalchemy import inspect
        inspector = inspect(engine)

        indexes = inspector.get_indexes("topics")
        index_names = [idx["name"] for idx in indexes]

        # Check for expected indexes
        assert any("external_id" in name for name in index_names)
        assert any("title" in name for name in index_names)
        assert any("rank" in name for name in index_names)
        assert any("fetch_time" in name for name in index_names)
        assert any("platform_fetch" in name for name in index_names)


class TestDatabaseModule:
    """Tests for database module functions."""

    def test_init_engine(self):
        """Test init_engine creates engine with correct settings."""
        engine = init_engine(":memory:")
        assert engine is not None
        assert "sqlite" in str(engine.url)

    def test_init_db(self):
        """Test init_db creates all tables."""
        engine = init_engine(":memory:")
        init_db(engine)

        from sqlalchemy import inspect
        inspector = inspect(engine)

        tables = inspector.get_table_names()
        assert "platforms" in tables
        assert "topics" in tables

    def test_get_session(self):
        """Test get_session creates a usable session."""
        engine = init_engine(":memory:")
        init_db(engine)

        session = get_session(engine)
        assert session is not None

        # Test session is functional
        platform = Platform(
            name="test",
            display_name="Test Platform",
            spider_class="TestSpider"
        )
        session.add(platform)
        session.commit()

        assert platform.id is not None
        session.close()
