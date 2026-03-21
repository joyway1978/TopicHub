"""Statistics API endpoints."""

from datetime import datetime, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, distinct

from core.models import Platform, Topic
from core.queue import SQLiteQueue
from web.backend.app.dependencies import get_db, get_queue, get_cache
from web.backend.app.schemas import StatsSummary, QueueStats, PlatformStats
from core.cache import FileCache

router = APIRouter()


@router.get("/summary", response_model=StatsSummary)
async def get_stats_summary(
    db: Session = Depends(get_db),
    queue: SQLiteQueue = Depends(get_queue),
    cache: FileCache = Depends(get_cache)
):
    """Get overall statistics summary.

    Returns aggregated statistics across all platforms including:
    - Total/active platform counts
    - Topic counts (total, last 24h, last 7d)
    - Queue status counts

    Args:
        db: Database session
        queue: Task queue
        cache: Cache manager

    Returns:
        StatsSummary with overall statistics
    """
    cache_key = "stats:summary"

    # Try cache
    cached = cache.get(cache_key)
    if cached:
        return StatsSummary(**cached)

    # Platform stats
    total_platforms = db.query(Platform).count()
    active_platforms = db.query(Platform).filter(Platform.is_active == True).count()

    # Topic stats
    total_topics = db.query(Topic).count()

    last_24h = datetime.now() - timedelta(hours=24)
    topics_24h = db.query(Topic).filter(Topic.fetch_time >= last_24h).count()

    last_7d = datetime.now() - timedelta(days=7)
    topics_7d = db.query(Topic).filter(Topic.fetch_time >= last_7d).count()

    # Queue stats
    queue_stats = queue.get_stats()

    response = StatsSummary(
        total_platforms=total_platforms,
        active_platforms=active_platforms,
        total_topics=total_topics,
        topics_last_24h=topics_24h,
        topics_last_7d=topics_7d,
        queue_pending=queue_stats.get("pending", 0),
        queue_processing=queue_stats.get("processing", 0),
        queue_completed=queue_stats.get("completed", 0),
        queue_failed=queue_stats.get("failed", 0)
    )

    # Cache for 1 minute
    cache.set(cache_key, response.model_dump(mode="json"), ttl=60)

    return response


@router.get("/queue", response_model=QueueStats)
async def get_queue_stats(
    queue: SQLiteQueue = Depends(get_queue)
):
    """Get task queue statistics.

    Args:
        queue: Task queue

    Returns:
        QueueStats with task counts by status
    """
    stats = queue.get_stats()
    return QueueStats(
        pending=stats.get("pending", 0),
        processing=stats.get("processing", 0),
        completed=stats.get("completed", 0),
        failed=stats.get("failed", 0),
        total=sum(stats.values())
    )


@router.get("/platforms", response_model=List[PlatformStats])
async def get_platforms_stats(
    db: Session = Depends(get_db),
    cache: FileCache = Depends(get_cache)
):
    """Get statistics for all platforms.

    Args:
        db: Database session
        cache: Cache manager

    Returns:
        List of PlatformStats for each platform
    """
    cache_key = "stats:platforms"

    # Try cache
    cached = cache.get(cache_key)
    if cached:
        return [PlatformStats(**p) for p in cached]

    platforms = db.query(Platform).all()
    last_24h = datetime.now() - timedelta(hours=24)

    stats = []
    for platform in platforms:
        total_topics = (
            db.query(Topic)
            .filter(Topic.platform_id == platform.id)
            .count()
        )

        topics_24h = (
            db.query(Topic)
            .filter(
                Topic.platform_id == platform.id,
                Topic.fetch_time >= last_24h
            )
            .count()
        )

        latest_fetch = (
            db.query(Topic)
            .filter(Topic.platform_id == platform.id)
            .order_by(desc(Topic.fetch_time))
            .first()
        )

        stats.append(PlatformStats(
            platform_id=platform.id,
            platform_name=platform.name,
            total_topics=total_topics,
            latest_fetch=latest_fetch.fetch_time if latest_fetch else None,
            topics_last_24h=topics_24h
        ))

    # Cache for 2 minutes
    cache.set(cache_key, [s.model_dump(mode="json") for s in stats], ttl=120)

    return stats


@router.get("/timeline")
async def get_stats_timeline(
    platform: Optional[str] = Query(None, description="Filter by platform"),
    days: int = Query(7, ge=1, le=30, description="Number of days"),
    db: Session = Depends(get_db)
):
    """Get topic count timeline.

    Returns daily topic counts for the specified time period.
    Useful for generating charts and graphs.

    Args:
        platform: Optional platform filter
        days: Number of days to include
        db: Database session

    Returns:
        Dictionary with dates and topic counts
    """
    start_date = datetime.now() - timedelta(days=days)

    # Build query
    query = db.query(
        func.date(Topic.fetch_time).label("date"),
        func.count(Topic.id).label("count")
    ).filter(Topic.fetch_time >= start_date)

    if platform:
        query = query.join(Platform).filter(Platform.name == platform)

    # Group by date and order
    results = (
        query.group_by(func.date(Topic.fetch_time))
        .order_by("date")
        .all()
    )

    return {
        "timeline": [
            {"date": r.date, "count": r.count}
            for r in results
        ],
        "days": days,
        "platform": platform,
        "total": sum(r.count for r in results)
    }


@router.get("/categories")
async def get_category_distribution(
    platform: Optional[str] = Query(None, description="Filter by platform"),
    hours: int = Query(24, ge=1, le=168, description="Time window in hours"),
    db: Session = Depends(get_db)
):
    """Get topic distribution by category.

    Args:
        platform: Optional platform filter
        hours: Time window in hours
        db: Database session

    Returns:
        Dictionary with category counts
    """
    threshold = datetime.now() - timedelta(hours=hours)

    query = (
        db.query(
            Topic.category,
            func.count(Topic.id).label("count")
        )
        .filter(
            Topic.fetch_time >= threshold,
            Topic.category.isnot(None)
        )
    )

    if platform:
        query = query.join(Platform).filter(Platform.name == platform)

    results = (
        query.group_by(Topic.category)
        .order_by(desc("count"))
        .all()
    )

    return {
        "categories": [
            {"category": r.category or "uncategorized", "count": r.count}
            for r in results
        ],
        "hours": hours,
        "platform": platform,
        "total": sum(r.count for r in results)
    }


@router.get("/hot-topics")
async def get_hot_topics(
    platform: Optional[str] = Query(None, description="Filter by platform"),
    limit: int = Query(20, ge=1, le=100, description="Number of topics"),
    hours: int = Query(24, ge=1, le=72, description="Time window"),
    db: Session = Depends(get_db)
):
    """Get hottest topics based on hot_value.

    Note: hot_value is stored as string and may have different
    formats across platforms. Results are sorted by rank.

    Args:
        platform: Optional platform filter
        limit: Number of topics to return
        hours: Time window in hours
        db: Database session

    Returns:
        Dictionary with hot topics
    """
    threshold = datetime.now() - timedelta(hours=hours)

    query = (
        db.query(Topic, Platform.name.label("platform_name"))
        .join(Platform)
        .filter(
            Topic.fetch_time >= threshold,
            Topic.hot_value.isnot(None)
        )
    )

    if platform:
        query = query.filter(Platform.name == platform)

    # Get latest fetch for each topic (by external_id)
    subquery = (
        db.query(
            Topic.external_id,
            func.max(Topic.fetch_time).label("max_fetch_time")
        )
        .filter(Topic.fetch_time >= threshold)
        .group_by(Topic.external_id)
        .subquery()
    )

    query = query.join(
        subquery,
        (Topic.external_id == subquery.c.external_id) &
        (Topic.fetch_time == subquery.c.max_fetch_time)
    )

    # Order by rank (lower is hotter)
    topics = (
        query.order_by(Topic.rank)
        .limit(limit)
        .all()
    )

    return {
        "topics": [
            {
                "id": t.Topic.id,
                "external_id": t.Topic.external_id,
                "title": t.Topic.title,
                "rank": t.Topic.rank,
                "hot_value": t.Topic.hot_value,
                "platform": t.platform_name,
                "url": t.Topic.url,
                "category": t.Topic.category
            }
            for t in topics
        ],
        "hours": hours,
        "platform": platform,
        "total": len(topics)
    }
