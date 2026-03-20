"""Data models for Topic Hub."""

from dataclasses import dataclass, asdict, field
from datetime import datetime
from typing import Optional, Dict, Any
import json


@dataclass
class HotTopic:
    """Represents a hot topic from any platform.
    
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
