"""Pydantic schemas for API request/response models."""

from datetime import datetime
from typing import Optional, Dict, Any, List

from pydantic import BaseModel, ConfigDict


class PlatformResponse(BaseModel):
    """Platform information response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    display_name: str
    description: Optional[str] = None
    is_active: bool = True
    requires_auth: bool = False
    fetch_interval_minutes: int = 30
    last_fetch_at: Optional[datetime] = None
    last_fetch_status: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class PlatformSummary(BaseModel):
    """Simplified platform summary."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    display_name: str
    is_active: bool


class TopicResponse(BaseModel):
    """Topic information response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    platform_id: int
    platform: str  # Platform name for display
    external_id: str
    title: str
    rank: int
    hot_value: Optional[str] = None
    url: Optional[str] = None
    category: Optional[str] = None
    extra_data: Dict[str, Any] = {}
    fetch_time: datetime
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_orm(cls, obj: Any) -> "TopicResponse":
        """Create response from ORM object."""
        # Get platform name from the related Platform object if available
        platform_name = obj.platform.name if hasattr(obj, 'platform') and obj.platform else str(obj.platform_id)

        return cls(
            id=obj.id,
            platform_id=obj.platform_id,
            platform=platform_name,
            external_id=obj.external_id,
            title=obj.title,
            rank=obj.rank,
            hot_value=obj.hot_value,
            url=obj.url,
            category=obj.category,
            extra_data=obj.extra_data or {},
            fetch_time=obj.fetch_time,
            created_at=obj.created_at,
            updated_at=obj.updated_at
        )


class TopicDetailResponse(BaseModel):
    """Detailed topic response with platform info."""

    id: int
    external_id: str
    title: str
    rank: int
    hot_value: Optional[str] = None
    url: Optional[str] = None
    category: Optional[str] = None
    extra_data: Dict[str, Any] = {}
    fetch_time: datetime
    platform: Dict[str, Any]


class TopicListResponse(BaseModel):
    """Paginated list of topics."""

    items: List[TopicResponse]
    total: int
    limit: int
    offset: int

    @property
    def has_more(self) -> bool:
        """Check if there are more results available."""
        return self.offset + len(self.items) < self.total


class PlatformStats(BaseModel):
    """Platform statistics."""

    platform_id: int
    platform_name: str
    total_topics: int
    latest_fetch: Optional[datetime] = None
    topics_last_24h: int


class StatsSummary(BaseModel):
    """Overall statistics summary."""

    total_platforms: int
    active_platforms: int
    total_topics: int
    topics_last_24h: int
    topics_last_7d: int
    queue_pending: int
    queue_processing: int
    queue_completed: int
    queue_failed: int


class FetchRequest(BaseModel):
    """Request to trigger a fetch operation."""

    platform: Optional[str] = None  # None = all platforms
    priority: int = 0


class FetchResponse(BaseModel):
    """Response from a fetch trigger request."""

    success: bool
    message: str
    task_id: Optional[int] = None
    platform: Optional[str] = None


class QueueStats(BaseModel):
    """Queue statistics response."""

    pending: int
    processing: int
    completed: int
    failed: int
    total: int


class TaskResponse(BaseModel):
    """Task information response."""

    id: int
    task_type: str
    payload: Dict[str, Any]
    status: str
    priority: int
    retry_count: int
    max_retries: int
    created_at: datetime
    scheduled_at: datetime
    processed_at: Optional[datetime] = None
    error_message: Optional[str] = None
