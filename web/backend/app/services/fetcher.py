"""Fetch service for executing platform fetch operations."""

import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from core.models import Platform, Topic, FetchResult
from core.queue import SQLiteQueue
from platforms.discovery import get_spider_class

logger = logging.getLogger(__name__)


@dataclass
class FetchServiceResult:
    """Result of a fetch operation."""

    success: bool
    platform: str
    count: int = 0
    error: Optional[str] = None
    fetch_time: datetime = None

    def __post_init__(self):
        if self.fetch_time is None:
            self.fetch_time = datetime.now()


class FetchService:
    """Service for fetching topics from platforms.

    This service handles the execution of fetch operations and
    persistence of results to the database.
    """

    def __init__(self, db: Session, queue: SQLiteQueue):
        """Initialize the fetch service.

        Args:
            db: Database session
            queue: Task queue for background operations
        """
        self.db = db
        self.queue = queue

    async def fetch_platform(
        self,
        platform_name: str,
        headless: bool = True,
        timeout: int = 60000
    ) -> FetchServiceResult:
        """Fetch topics from a specific platform.

        Args:
            platform_name: Name of the platform to fetch
            headless: Whether to run browser in headless mode
            timeout: Request timeout in milliseconds

        Returns:
            FetchServiceResult with operation results
        """
        logger.info("Starting fetch for platform: %s", platform_name)

        # Get platform from database
        platform = (
            self.db.query(Platform)
            .filter(Platform.name == platform_name)
            .first()
        )

        if not platform:
            return FetchServiceResult(
                success=False,
                platform=platform_name,
                error=f"Platform '{platform_name}' not found in database"
            )

        if not platform.is_active:
            return FetchServiceResult(
                success=False,
                platform=platform_name,
                error=f"Platform '{platform_name}' is not active"
            )

        # Get spider class
        try:
            spider_class = get_spider_class(platform_name)
        except ValueError as e:
            return FetchServiceResult(
                success=False,
                platform=platform_name,
                error=str(e)
            )

        # Update last fetch status
        platform.last_fetch_at = datetime.now()
        platform.last_fetch_status = "fetching"
        self.db.commit()

        try:
            # Create spider instance
            spider = spider_class(
                headless=headless,
                timeout=timeout,
                max_retries=1
            )

            # Execute fetch
            hot_topics = await spider.fetch()

            # Save topics to database
            saved_count = self._save_topics(platform.id, hot_topics)

            # Update platform status
            platform.last_fetch_status = "success"
            self.db.commit()

            logger.info(
                "Fetch completed for %s: %d topics fetched, %d saved",
                platform_name, len(hot_topics), saved_count
            )

            return FetchServiceResult(
                success=True,
                platform=platform_name,
                count=saved_count
            )

        except Exception as e:
            logger.exception("Fetch failed for %s", platform_name)

            # Update platform status
            platform.last_fetch_status = f"error: {str(e)[:50]}"
            self.db.commit()

            return FetchServiceResult(
                success=False,
                platform=platform_name,
                error=str(e)
            )

    def _save_topics(self, platform_id: int, hot_topics: list) -> int:
        """Save fetched topics to the database.

        Args:
            platform_id: ID of the platform
            hot_topics: List of HotTopic objects

        Returns:
            Number of topics saved
        """
        saved_count = 0
        fetch_time = datetime.now()

        for topic in hot_topics:
            try:
                db_topic = Topic(
                    platform_id=platform_id,
                    external_id=topic.id,
                    title=topic.title,
                    rank=topic.rank or 0,
                    hot_value=topic.hot_value,
                    url=topic.url,
                    category=topic.category,
                    extra_data=topic.extra,
                    fetch_time=fetch_time
                )
                self.db.add(db_topic)
                saved_count += 1
            except Exception as e:
                logger.warning("Failed to save topic %s: %s", topic.id, e)

        self.db.commit()
        return saved_count
