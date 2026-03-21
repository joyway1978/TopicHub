"""Tests for CLI fetch command."""

import pytest
import asyncio
from datetime import datetime
from unittest.mock import MagicMock, patch, AsyncMock
from pathlib import Path

from click.testing import CliRunner
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from cli.main import cli
from cli.commands.fetch import (
    fetch_single_platform,
    fetch_multiple_platforms,
    get_db_session,
    ensure_platform_in_db,
    save_topics_to_db,
)
from core.models import HotTopic, Platform, Topic, Base


class TestGetDbSession:
    """Tests for get_db_session function."""

    def test_create_session(self, tmp_path):
        """Test creating a database session."""
        db_url = f"sqlite:///{tmp_path}/test.db"
        session = get_db_session(db_url)
        assert session is not None
        session.close()

    def test_creates_tables(self, tmp_path):
        """Test that tables are created."""
        from sqlalchemy import text

        db_url = f"sqlite:///{tmp_path}/test.db"
        session = get_db_session(db_url)

        # Check if tables exist
        result = session.execute(
            text("SELECT name FROM sqlite_master WHERE type='table'")
        )
        tables = [row[0] for row in result]
        assert "platforms" in tables
        assert "topics" in tables

        session.close()


class TestEnsurePlatformInDb:
    """Tests for ensure_platform_in_db function."""

    @pytest.fixture
    def db_session(self, tmp_path):
        """Create a test database session."""
        engine = create_engine(f"sqlite:///{tmp_path}/test.db")
        Base.metadata.create_all(engine)
        Session = sessionmaker(bind=engine)
        session = Session()
        yield session
        session.close()

    @pytest.fixture
    def mock_spider_class(self):
        """Create a mock spider class."""
        class MockSpider:
            display_name = "Test Platform"
            description = "A test platform"
            requires_login = True
            default_url = "https://test.com"
            login_url = "https://test.com/login"
        return MockSpider

    def test_create_new_platform(self, db_session, mock_spider_class):
        """Test creating a new platform in database."""
        platform = ensure_platform_in_db(db_session, "test", mock_spider_class)

        assert platform.name == "test"
        assert platform.display_name == "Test Platform"
        assert platform.requires_auth is True
        assert platform.is_active is True

    def test_existing_platform(self, db_session, mock_spider_class):
        """Test that existing platform is returned."""
        # Create platform first
        platform1 = ensure_platform_in_db(db_session, "test", mock_spider_class)
        platform1_id = platform1.id

        # Call again
        platform2 = ensure_platform_in_db(db_session, "test", mock_spider_class)

        assert platform1_id == platform2.id
        assert platform2.name == "test"


class TestSaveTopicsToDb:
    """Tests for save_topics_to_db function."""

    @pytest.fixture
    def db_session(self, tmp_path):
        """Create a test database session."""
        engine = create_engine(f"sqlite:///{tmp_path}/test.db")
        Base.metadata.create_all(engine)
        Session = sessionmaker(bind=engine)
        session = Session()
        yield session
        session.close()

    @pytest.fixture
    def platform(self, db_session):
        """Create a test platform."""
        platform = Platform(
            name="test",
            display_name="Test Platform",
            spider_class="TestSpider"
        )
        db_session.add(platform)
        db_session.commit()
        return platform

    def test_save_new_topics(self, db_session, platform):
        """Test saving new topics."""
        topics = [
            HotTopic(id="1", platform="test", rank=1, title="Topic 1"),
            HotTopic(id="2", platform="test", rank=2, title="Topic 2"),
        ]

        count = save_topics_to_db(db_session, platform, topics)

        assert count == 2

        # Verify in database
        saved = db_session.query(Topic).all()
        assert len(saved) == 2
        assert saved[0].title == "Topic 1"
        assert saved[1].title == "Topic 2"

    def test_skip_existing_topics(self, db_session, platform):
        """Test that existing topics are skipped."""
        # Save first batch
        topics1 = [
            HotTopic(id="1", platform="test", rank=1, title="Topic 1"),
        ]
        save_topics_to_db(db_session, platform, topics1)

        # Save second batch with one duplicate
        topics2 = [
            HotTopic(id="1", platform="test", rank=1, title="Topic 1 Updated"),
            HotTopic(id="2", platform="test", rank=2, title="Topic 2"),
        ]
        count = save_topics_to_db(db_session, platform, topics2)

        assert count == 1  # Only Topic 2 is new

        saved = db_session.query(Topic).all()
        assert len(saved) == 2

    def test_empty_topics_list(self, db_session, platform):
        """Test saving empty list."""
        count = save_topics_to_db(db_session, platform, [])
        assert count == 0


class TestFetchSinglePlatform:
    """Tests for fetch_single_platform function."""

    @pytest.mark.asyncio
    @patch("cli.commands.fetch.get_spider_class")
    async def test_successful_fetch(self, mock_get_class):
        """Test successful platform fetch."""
        # Mock spider
        mock_spider = AsyncMock()
        mock_spider.fetch = AsyncMock(return_value=[
            HotTopic(id="1", platform="weibo", rank=1, title="Test"),
        ])
        mock_spider.requires_login = False

        mock_class = MagicMock()
        mock_class.return_value = mock_spider
        mock_class.display_name = "Weibo"
        mock_class.requires_login = False

        mock_get_class.return_value = mock_class

        result = await fetch_single_platform("weibo")

        assert result[0] == "weibo"
        assert len(result[1]) == 1
        assert result[2] is None

    @pytest.mark.asyncio
    @patch("cli.commands.fetch.get_spider_class")
    async def test_fetch_error(self, mock_get_class):
        """Test fetch with error."""
        # Mock spider that raises exception
        mock_spider = AsyncMock()
        mock_spider.fetch = AsyncMock(side_effect=Exception("Network error"))
        mock_spider.requires_login = False

        mock_class = MagicMock()
        mock_class.return_value = mock_spider
        mock_class.display_name = "Weibo"
        mock_class.requires_login = False

        mock_get_class.return_value = mock_class

        result = await fetch_single_platform("weibo")

        assert result[0] == "weibo"
        assert result[1] == []
        assert "Network error" in result[2]


class TestFetchMultiplePlatforms:
    """Tests for fetch_multiple_platforms function."""

    @pytest.mark.asyncio
    @patch("cli.commands.fetch.fetch_single_platform")
    async def test_fetch_multiple(self, mock_fetch):
        """Test fetching from multiple platforms."""
        mock_fetch.side_effect = [
            ("weibo", [HotTopic(id="1", platform="weibo", rank=1, title="W")], None),
            ("zhihu", [HotTopic(id="2", platform="zhihu", rank=1, title="Z")], None),
        ]

        results = await fetch_multiple_platforms(["weibo", "zhihu"])

        assert "weibo" in results
        assert "zhihu" in results
        assert results["weibo"]["count"] == 1
        assert results["zhihu"]["count"] == 1

    @pytest.mark.asyncio
    @patch("cli.commands.fetch.fetch_single_platform")
    async def test_fetch_with_error(self, mock_fetch):
        """Test fetching with one platform error."""
        mock_fetch.side_effect = [
            ("weibo", [HotTopic(id="1", platform="weibo", rank=1, title="W")], None),
            ("zhihu", [], "Connection failed"),
        ]

        results = await fetch_multiple_platforms(["weibo", "zhihu"])

        assert results["weibo"]["error"] is None
        assert results["zhihu"]["error"] == "Connection failed"


class TestFetchCommand:
    """Tests for fetch CLI command."""

    def test_fetch_no_platforms(self):
        """Test fetch without platforms."""
        runner = CliRunner()
        result = runner.invoke(cli, ["fetch"])

        assert result.exit_code != 0
        assert "Missing argument" in result.output or "PLATFORM" in result.output

    @patch("cli.commands.fetch.discover_spiders")
    @patch("cli.commands.fetch.asyncio.run")
    def test_fetch_invalid_platform(self, mock_run, mock_discover):
        """Test fetch with invalid platform."""
        mock_discover.return_value = {"weibo": MagicMock()}

        runner = CliRunner()
        result = runner.invoke(cli, ["fetch", "invalid"])

        assert result.exit_code == 1
        assert "Unknown platform" in result.output

    @patch("cli.commands.fetch.discover_spiders")
    @patch("cli.commands.fetch.asyncio.run")
    def test_fetch_valid_platform(self, mock_run, mock_discover):
        """Test fetch with valid platform."""
        mock_discover.return_value = {"weibo": MagicMock()}
        mock_run.return_value = {
            "weibo": {
                "topics": [HotTopic(id="1", platform="weibo", rank=1, title="Test")],
                "error": None,
                "count": 1
            }
        }

        runner = CliRunner()
        result = runner.invoke(cli, ["fetch", "weibo"])

        assert result.exit_code == 0
        mock_run.assert_called_once()

    @patch("cli.commands.fetch.discover_spiders")
    @patch("cli.commands.fetch.asyncio.run")
    @patch("cli.commands.fetch.get_db_session")
    def test_fetch_with_db(self, mock_get_db, mock_run, mock_discover, tmp_path):
        """Test fetch with database option."""
        mock_discover.return_value = {"weibo": MagicMock()}
        mock_run.return_value = {
            "weibo": {
                "topics": [HotTopic(id="1", platform="weibo", rank=1, title="Test")],
                "error": None,
                "count": 1
            }
        }

        # Mock database session
        mock_session = MagicMock()
        mock_platform = MagicMock()
        mock_platform.id = 1
        mock_session.query.return_value.filter_by.return_value.first.return_value = mock_platform
        mock_get_db.return_value = mock_session

        runner = CliRunner()
        result = runner.invoke(cli, ["fetch", "weibo", "--db"])

        assert result.exit_code == 0
