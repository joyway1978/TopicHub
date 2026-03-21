"""Data models for Topic Hub."""

from dataclasses import dataclass, asdict, field
from datetime import datetime
from typing import Optional, Dict, Any, List
import json

# SQLAlchemy imports
from sqlalchemy import String, Integer, DateTime, JSON, ForeignKey, Index
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Base class for SQLAlchemy models."""
    pass


class Platform(Base):
    """Platform configuration table.

    Stores metadata and configuration for each supported platform.
    """
    __tablename__ = "platforms"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(100))
    description: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    is_active: Mapped[bool] = mapped_column(default=True)
    requires_auth: Mapped[bool] = mapped_column(default=False)
    spider_class: Mapped[str] = mapped_column(String(100))
    spider_config: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    fetch_interval_minutes: Mapped[int] = mapped_column(default=30)
    last_fetch_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    last_fetch_status: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now().replace(microsecond=0))
    updated_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now().replace(microsecond=0),
        onupdate=lambda: datetime.now().replace(microsecond=0)
    )

    # Relationship to topics
    topics: Mapped[List["Topic"]] = relationship("Topic", back_populates="platform")

    def __repr__(self) -> str:
        return f"<Platform(id={self.id}, name='{self.name}', display_name='{self.display_name}')>"


class Topic(Base):
    """Topic data table.

    Stores hot topics fetched from various platforms.
    """
    __tablename__ = "topics"

    id: Mapped[int] = mapped_column(primary_key=True)
    platform_id: Mapped[int] = mapped_column(ForeignKey("platforms.id"))
    external_id: Mapped[str] = mapped_column(String(100), index=True)
    title: Mapped[str] = mapped_column(String(500), index=True)
    rank: Mapped[int] = mapped_column(index=True)
    hot_value: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    url: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    category: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    extra_data: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    fetch_time: Mapped[datetime] = mapped_column(index=True)
    created_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now().replace(microsecond=0),
        index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now().replace(microsecond=0),
        onupdate=lambda: datetime.now().replace(microsecond=0)
    )

    # Relationship to platform
    platform: Mapped["Platform"] = relationship("Platform", back_populates="topics")

    __table_args__ = (
        Index("ix_topics_platform_fetch", "platform_id", "fetch_time"),
    )

    def __repr__(self) -> str:
        return f"<Topic(id={self.id}, platform_id={self.platform_id}, title='{self.title[:50]}...')>"

    def to_hot_topic(self) -> "HotTopic":
        """Convert Topic to HotTopic dataclass for backward compatibility."""
        return HotTopic(
            id=self.external_id,
            platform=self.platform.name if self.platform else "",
            rank=self.rank,
            title=self.title,
            url=self.url or "",
            hot_value=self.hot_value or "",
            category=self.category or "",
            created_at=self.fetch_time,
            extra=self.extra_data
        )


# Keep backward compatibility with existing HotTopic dataclass
@dataclass
class HotTopic:
    """Represents a hot topic from any platform.

    This dataclass is kept for backward compatibility and data transfer.
    Use Topic SQLAlchemy model for database operations.

    Attributes:
        id: Unique identifier for the topic
        platform: Platform name (e.g., 'weibo', 'zhihu')
        title: Topic title
        rank: Ranking position (optional)
        hot_value: Hot value as string (optional)
        url: URL to the topic (optional)
        category: Topic category (optional)
        created_at: Timestamp when the topic was created
        extra: Additional platform-specific data
    """
    id: str
    platform: str
    title: str
    rank: Optional[int] = None
    hot_value: Optional[str] = None
    url: Optional[str] = None
    category: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    extra: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert HotTopic to dictionary with ISO format datetime."""
        result = asdict(self)
        result['created_at'] = self.created_at.isoformat()
        return result

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'HotTopic':
        """Create HotTopic from dictionary, parsing ISO format datetime."""
        data = data.copy()  # Don't modify original
        if isinstance(data.get('created_at'), str):
            data['created_at'] = datetime.fromisoformat(data['created_at'])
        return cls(**data)

    def to_db_tuple(self) -> tuple:
        """Convert HotTopic to tuple for database storage."""
        return (
            self.id, self.platform, self.rank, self.title,
            self.hot_value, self.url, self.category,
            self.created_at.isoformat(),
            json.dumps(self.extra, ensure_ascii=False)
        )

    @classmethod
    def from_db_row(cls, row: tuple) -> 'HotTopic':
        """Create HotTopic from database row tuple."""
        return cls(
            id=row[0], platform=row[1], rank=row[2], title=row[3],
            hot_value=row[4], url=row[5], category=row[6],
            created_at=datetime.fromisoformat(row[7]),
            extra=json.loads(row[8]) if row[8] else {}
        )


@dataclass
class FetchResult:
    """Result of fetching topics from a platform.

    Attributes:
        platform: Platform name
        topics: List of HotTopic objects
        count: Number of topics fetched
        fetch_time: Timestamp when fetch occurred
        error: Error message if fetch failed
    """
    platform: str
    topics: list
    count: int
    fetch_time: datetime = field(default_factory=datetime.now)
    error: Optional[str] = None

    @property
    def success(self) -> bool:
        """True if fetch was successful (no error)."""
        return self.error is None
