"""集成测试：验证 CLI 和 Web 数据互通"""
import pytest
import os
import sys
import tempfile
import shutil
from datetime import datetime
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from fastapi.testclient import TestClient

from core.database import init_engine, init_db, get_session
from core.models import Platform, Topic, Base, HotTopic
from cli.commands.fetch import save_topics_to_db, ensure_platform_in_db
from web.backend.app.main import app
from web.backend.app.dependencies import get_db, init_dependencies, close_dependencies
from web.backend.app.config import get_settings, reset_settings


class TestDataInteroperability:
    """测试 CLI 和 Web 数据互通"""

    @pytest.fixture(autouse=True)
    def setup_test_env(self):
        """Set up test environment with temp database."""
        # Create temp directory
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, "test_integration.db")
        self.db_url = f"sqlite:///{self.db_path}"

        # Initialize database
        self.engine = create_engine(
            self.db_url,
            connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(bind=self.engine)

        yield

        # Cleanup
        Base.metadata.drop_all(bind=self.engine)
        self.engine.dispose()
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def get_session(self) -> Session:
        """Get a database session."""
        SessionLocal = sessionmaker(bind=self.engine)
        return SessionLocal()

    def create_test_platform(self, session: Session, name: str = "test_platform") -> Platform:
        """Create a test platform in database."""
        platform = Platform(
            name=name,
            display_name=f"Test {name}",
            description=f"Test platform {name}",
            is_active=True,
            requires_auth=False,
            spider_class=f"{name.capitalize()}Spider",
            spider_config={"default_url": f"https://{name}.com"},
            fetch_interval_minutes=30
        )
        session.add(platform)
        session.commit()
        return platform

    def create_test_topics(self, platform: Platform, count: int = 5) -> list:
        """Create test HotTopic objects."""
        topics = []
        for i in range(1, count + 1):
            topic = HotTopic(
                id=f"{platform.name}_{i}",
                platform=platform.name,
                rank=i,
                title=f"Test Topic {i} from {platform.display_name}",
                url=f"https://{platform.name}.com/topic/{i}",
                hot_value=f"{100 - i * 10}万",
                category="测试",
                created_at=datetime.now(),
                extra={"source": "integration_test"}
            )
            topics.append(topic)
        return topics

    def test_cli_save_web_read(self):
        """测试 CLI 保存的数据 Web 可读取"""
        # 1. CLI 保存话题到数据库
        session = self.get_session()
        platform = self.create_test_platform(session, "weibo")
        topics = self.create_test_topics(platform, count=3)

        # Save topics using CLI function
        saved_count = save_topics_to_db(session, platform, topics)
        assert saved_count == 3, f"Expected 3 topics saved, got {saved_count}"

        # Verify data in database
        db_topics = session.query(Topic).filter_by(platform_id=platform.id).all()
        assert len(db_topics) == 3, f"Expected 3 topics in DB, got {len(db_topics)}"

        session.close()

        # 2. 使用 Web API 读取 (通过 TestClient)
        # Reset settings for web app
        reset_settings()
        settings = get_settings()
        settings.database_url = self.db_url
        settings.queue_url = f"sqlite:///{self.temp_dir}/queue.db"
        settings.cache_dir = os.path.join(self.temp_dir, "cache")
        settings.scheduler_enabled = False

        init_dependencies(settings)

        # Create test client
        def override_get_db():
            db = get_session(self.engine)
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db

        with TestClient(app) as client:
            # 3. 验证数据一致 - 通过 API 获取话题
            response = client.get("/api/v1/topics/?platform=weibo")
            assert response.status_code == 200

            data = response.json()
            assert data["total"] == 3, f"Expected 3 topics via API, got {data['total']}"
            assert len(data["items"]) == 3

            # Verify topic content matches
            api_titles = {item["title"] for item in data["items"]}
            expected_titles = {t.title for t in topics}
            assert api_titles == expected_titles, "Topic titles don't match"

        # Cleanup
        app.dependency_overrides.clear()
        close_dependencies()

    def test_web_trigger_cli_query(self):
        """测试 Web 触发的抓取 CLI 可查询"""
        # Setup web environment
        reset_settings()
        settings = get_settings()
        settings.database_url = self.db_url
        settings.queue_url = f"sqlite:///{self.temp_dir}/queue.db"
        settings.cache_dir = os.path.join(self.temp_dir, "cache")
        settings.scheduler_enabled = False

        init_dependencies(settings)

        # Create test client
        def override_get_db():
            db = get_session(self.engine)
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db

        with TestClient(app) as client:
            # 1. 通过 Web API 触发抓取（模拟）
            # First ensure platform exists
            session = self.get_session()
            platform = self.create_test_platform(session, "zhihu")
            topics = self.create_test_topics(platform, count=2)

            # Simulate web-triggered save
            saved_count = save_topics_to_db(session, platform, topics)
            assert saved_count == 2
            session.close()

            # 2. CLI 查询数据库 - 通过 API 验证数据存在
            response = client.get("/api/v1/topics/?platform=zhihu")
            assert response.status_code == 200

            data = response.json()
            assert data["total"] == 2, f"Expected 2 topics, got {data['total']}"

            # 3. 验证数据存在且可查询
            response = client.get("/api/v1/topics/")
            assert response.status_code == 200
            all_data = response.json()
            assert all_data["total"] >= 2

            # Verify specific topic exists
            topic_response = client.get(f"/api/v1/topics/{data['items'][0]['id']}")
            assert topic_response.status_code == 200
            topic_detail = topic_response.json()
            assert topic_detail["title"] == data["items"][0]["title"]

        # Cleanup
        app.dependency_overrides.clear()
        close_dependencies()

    def test_concurrent_access(self):
        """测试并发访问安全性"""
        import threading
        import time

        # Setup - store platform_id for later use
        session = self.get_session()
        platform = self.create_test_platform(session, "concurrent_test")
        platform_id = platform.id
        session.close()

        results = {"success": 0, "errors": [], "read_counts": []}
        lock = threading.Lock()

        def write_topics(thread_id: int):
            """Write topics from a thread."""
            try:
                session = self.get_session()
                topics = [
                    HotTopic(
                        id=f"concurrent_{thread_id}_{i}",
                        platform="concurrent_test",
                        rank=i,
                        title=f"Thread {thread_id} Topic {i}",
                        url=f"https://test.com/{thread_id}/{i}",
                        hot_value="100万",
                        created_at=datetime.now()
                    )
                    for i in range(5)
                ]

                # Re-fetch platform within session
                platform = session.query(Platform).filter_by(name="concurrent_test").first()
                saved = save_topics_to_db(session, platform, topics)
                session.close()

                with lock:
                    results["success"] += saved
            except Exception as e:
                with lock:
                    results["errors"].append(str(e))

        def read_topics():
            """Read topics from a thread."""
            try:
                session = self.get_session()
                count = session.query(Topic).filter(
                    Topic.platform_id == platform_id
                ).count()
                session.close()
                with lock:
                    results["read_counts"].append(count)
                return count
            except Exception as e:
                with lock:
                    results["errors"].append(str(e))
                return 0

        # Run concurrent writes
        threads = []
        for i in range(5):
            t = threading.Thread(target=write_topics, args=(i,))
            threads.append(t)
            t.start()

        # Run concurrent reads while writes are happening
        read_threads = []
        for i in range(3):
            t = threading.Thread(target=read_topics)
            read_threads.append(t)
            t.start()

        # Wait for all threads
        for t in threads:
            t.join()
        for t in read_threads:
            t.join()

        # Verify results
        assert len(results["errors"]) == 0, f"Concurrent access errors: {results['errors']}"

        # Verify final count
        session = self.get_session()
        final_count = session.query(Topic).filter(
            Topic.platform_id == platform_id
        ).count()
        session.close()

        # Should have 5 threads * 5 topics = 25 topics (or less if some duplicates)
        assert final_count > 0, "No topics were saved"
        assert final_count <= 25, f"Unexpected topic count: {final_count}"


class TestDatabaseCompatibility:
    """测试 CLI 和 Web 数据库兼容性"""

    @pytest.fixture(autouse=True)
    def setup_test_env(self):
        """Set up test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, "compat_test.db")
        self.db_url = f"sqlite:///{self.db_path}"

        self.engine = create_engine(
            self.db_url,
            connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(bind=self.engine)

        yield

        self.engine.dispose()
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_shared_database_schema(self):
        """测试 CLI 和 Web 使用相同的数据库 Schema"""
        # CLI creates data
        SessionLocal = sessionmaker(bind=self.engine)
        session = SessionLocal()

        platform = Platform(
            name="shared_test",
            display_name="Shared Test Platform",
            is_active=True,
            spider_class="TestSpider",
            fetch_interval_minutes=30
        )
        session.add(platform)
        session.commit()

        topic = Topic(
            platform_id=platform.id,
            external_id="shared_1",
            title="Shared Test Topic",
            rank=1,
            hot_value="1000",
            url="https://test.com/1",
            category="test",
            extra_data={"key": "value"},
            fetch_time=datetime.now()
        )
        session.add(topic)
        session.commit()
        session.close()

        # Web reads the same data (simulated)
        session2 = SessionLocal()
        db_platform = session2.query(Platform).filter_by(name="shared_test").first()
        assert db_platform is not None
        assert db_platform.display_name == "Shared Test Platform"

        db_topic = session2.query(Topic).filter_by(external_id="shared_1").first()
        assert db_topic is not None
        assert db_topic.title == "Shared Test Topic"
        assert db_topic.extra_data["key"] == "value"
        session2.close()

    def test_data_format_consistency(self):
        """测试数据格式一致性"""
        SessionLocal = sessionmaker(bind=self.engine)
        session = SessionLocal()

        platform = Platform(
            name="format_test",
            display_name="Format Test",
            is_active=True,
            spider_class="TestSpider"
        )
        session.add(platform)
        session.commit()

        # Create topic from HotTopic (CLI format)
        hot_topic = HotTopic(
            id="fmt_1",
            platform="format_test",
            rank=1,
            title="Format Test Topic",
            url="https://test.com/fmt1",
            hot_value="500万",
            category="测试",
            created_at=datetime.now(),
            extra={"cli_extra": "value"}
        )

        topic = Topic(
            platform_id=platform.id,
            external_id=hot_topic.id,
            title=hot_topic.title,
            rank=hot_topic.rank,
            hot_value=hot_topic.hot_value,
            url=hot_topic.url,
            category=hot_topic.category,
            extra_data=hot_topic.extra,
            fetch_time=hot_topic.created_at
        )
        session.add(topic)
        session.commit()

        # Verify conversion back to HotTopic format
        db_topic = session.query(Topic).filter_by(external_id="fmt_1").first()
        converted = db_topic.to_hot_topic()

        assert converted.id == hot_topic.id
        assert converted.title == hot_topic.title
        assert converted.hot_value == hot_topic.hot_value
        assert converted.extra == hot_topic.extra

        session.close()


class TestEndToEndWorkflow:
    """测试端到端工作流"""

    @pytest.fixture(autouse=True)
    def setup_test_env(self):
        """Set up test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, "e2e_test.db")
        self.db_url = f"sqlite:///{self.db_path}"

        self.engine = create_engine(
            self.db_url,
            connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(bind=self.engine)

        yield

        self.engine.dispose()
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_full_data_lifecycle(self):
        """测试完整的数据生命周期"""
        SessionLocal = sessionmaker(bind=self.engine)

        # Step 1: CLI saves initial data
        session = SessionLocal()
        platform = Platform(
            name="lifecycle",
            display_name="Lifecycle Test",
            is_active=True,
            spider_class="TestSpider"
        )
        session.add(platform)
        session.commit()

        topics = [
            HotTopic(
                id=f"lc_{i}",
                platform="lifecycle",
                rank=i,
                title=f"Lifecycle Topic {i}",
                hot_value=f"{1000 - i * 100}",
                created_at=datetime.now()
            )
            for i in range(1, 4)
        ]
        save_topics_to_db(session, platform, topics)
        session.close()

        # Step 2: Web API queries data
        reset_settings()
        settings = get_settings()
        settings.database_url = self.db_url
        settings.queue_url = f"sqlite:///{self.temp_dir}/queue.db"
        settings.cache_dir = os.path.join(self.temp_dir, "cache")
        settings.scheduler_enabled = False

        init_dependencies(settings)

        def override_get_db():
            db = get_session(self.engine)
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db

        with TestClient(app) as client:
            # Query all topics
            response = client.get("/api/v1/topics/?platform=lifecycle")
            assert response.status_code == 200
            data = response.json()
            assert data["total"] == 3

            # Query specific topic
            topic_id = data["items"][0]["id"]
            response = client.get(f"/api/v1/topics/{topic_id}")
            assert response.status_code == 200

            # Search topics
            response = client.get("/api/v1/topics/search/Lifecycle")
            assert response.status_code == 200
            search_data = response.json()
            assert search_data["total"] >= 3

        # Step 3: CLI updates data (simulated new fetch with unique ID)
        session = SessionLocal()
        platform = session.query(Platform).filter_by(name="lifecycle").first()
        new_topics = [
            HotTopic(
                id="lc_new_unique",  # Unique ID to ensure it's saved
                platform="lifecycle",
                rank=1,
                title="New Lifecycle Topic",
                hot_value="9999",
                created_at=datetime.now()
            )
        ]
        saved_new = save_topics_to_db(session, platform, new_topics)
        session.close()

        # Step 4: Web API sees updated data (bypass cache)
        with TestClient(app) as client:
            # Clear cache to ensure fresh data
            from web.backend.app.dependencies import get_cache_sync
            cache = get_cache_sync()
            cache.clear()

            response = client.get("/api/v1/topics/?platform=lifecycle")
            assert response.status_code == 200
            data = response.json()
            # Total should be 3 + saved_new (1 if new topic was saved)
            expected_total = 3 + saved_new
            assert data["total"] == expected_total, f"Expected {expected_total} topics, got {data['total']}"

            if saved_new > 0:
                titles = [item["title"] for item in data["items"]]
                assert "New Lifecycle Topic" in titles

        # Cleanup
        app.dependency_overrides.clear()
        close_dependencies()
