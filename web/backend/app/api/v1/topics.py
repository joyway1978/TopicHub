"""Topics API endpoints."""

from typing import List, Optional
from datetime import datetime, timedelta, date

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import desc, func

from core.models import Topic, Platform
from web.backend.app.dependencies import get_db, get_cache
from web.backend.app.schemas import TopicResponse, TopicListResponse, TopicDetailResponse
from core.cache import FileCache

router = APIRouter()


@router.get("/", response_model=TopicListResponse)
async def get_topics(
    platform: Optional[str] = Query(None, description="Filter by platform name"),
    category: Optional[str] = Query(None, description="Filter by category"),
    date: Optional[str] = Query(None, description="Filter by date (YYYY-MM-DD)"),
    start_date: Optional[str] = Query(None, description="Start date for range filter (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date for range filter (YYYY-MM-DD)"),
    limit: int = Query(50, ge=1, le=100, description="Number of results to return"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    db: Session = Depends(get_db),
    cache: FileCache = Depends(get_cache)
):
    """Get paginated list of topics.

    Returns topics sorted by fetch time (newest first).
    Can be filtered by platform name or category.

    Args:
        platform: Optional platform name filter
        category: Optional category filter
        limit: Maximum number of results (1-100)
        offset: Number of results to skip for pagination
        db: Database session
        cache: Cache manager

    Returns:
        TopicListResponse with items and pagination info
    """
    # Build cache key
    cache_key = f"topics:{platform}:{category}:{date}:{start_date}:{end_date}:{limit}:{offset}"

    # Try to get from cache
    cached = cache.get(cache_key)
    if cached:
        return TopicListResponse(**cached)

    # Build query with platform joined
    query = db.query(Topic).options(joinedload(Topic.platform))

    # Apply date filters
    if date:
        # Filter by specific date
        try:
            filter_date = datetime.strptime(date, "%Y-%m-%d").date()
            next_day = filter_date + timedelta(days=1)
            query = query.filter(
                Topic.created_at >= datetime.combine(filter_date, datetime.min.time()),
                Topic.created_at < datetime.combine(next_day, datetime.min.time())
            )
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD")

    if start_date:
        try:
            start = datetime.strptime(start_date, "%Y-%m-%d")
            query = query.filter(Topic.created_at >= start)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid start_date format. Use YYYY-MM-DD")

    if end_date:
        try:
            end = datetime.strptime(end_date, "%Y-%m-%d")
            # Include the full end date
            end = end.replace(hour=23, minute=59, second=59)
            query = query.filter(Topic.created_at <= end)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid end_date format. Use YYYY-MM-DD")

    if platform:
        query = query.join(Platform).filter(Platform.name == platform)

    if category:
        query = query.filter(Topic.category == category)

    # Get total count
    total = query.count()

    # Get paginated results
    topics = (
        query.order_by(desc(Topic.fetch_time))
        .offset(offset)
        .limit(limit)
        .all()
    )

    # Build response
    response = TopicListResponse(
        items=[TopicResponse.from_orm(t) for t in topics],
        total=total,
        limit=limit,
        offset=offset
    )

    # Cache for 5 minutes
    cache.set(cache_key, response.model_dump(mode="json"), ttl=300)

    return response


@router.get("/{topic_id}", response_model=TopicDetailResponse)
async def get_topic(
    topic_id: int,
    db: Session = Depends(get_db),
    cache: FileCache = Depends(get_cache)
):
    """Get detailed information about a specific topic.

    Args:
        topic_id: The unique topic ID
        db: Database session
        cache: Cache manager

    Returns:
        TopicDetailResponse with full topic information

    Raises:
        HTTPException: If topic not found
    """
    # Try cache first
    cache_key = f"topic:{topic_id}"
    cached = cache.get(cache_key)
    if cached:
        return TopicDetailResponse(**cached)

    topic = db.query(Topic).filter(Topic.id == topic_id).first()

    if not topic:
        raise HTTPException(status_code=404, detail=f"Topic {topic_id} not found")

    # Get platform info
    platform = db.query(Platform).filter(Platform.id == topic.platform_id).first()

    # Build response
    response = TopicDetailResponse(
        id=topic.id,
        external_id=topic.external_id,
        title=topic.title,
        rank=topic.rank,
        hot_value=topic.hot_value,
        url=topic.url,
        category=topic.category,
        extra_data=topic.extra_data,
        fetch_time=topic.fetch_time,
        platform={
            "id": platform.id if platform else None,
            "name": platform.name if platform else None,
            "display_name": platform.display_name if platform else None
        }
    )

    # Cache for 10 minutes
    cache.set(cache_key, response.model_dump(mode="json"), ttl=600)

    return response


@router.get("/{topic_id}/history", response_model=List[TopicResponse])
async def get_topic_history(
    topic_id: int,
    hours: int = Query(24, ge=1, le=168, description="Hours of history to retrieve"),
    db: Session = Depends(get_db)
):
    """Get historical data for a topic.

    Returns previous entries for the same topic (matched by external_id)
    within the specified time range.

    Args:
        topic_id: The topic ID to get history for
        hours: Number of hours to look back (1-168 = 7 days)
        db: Database session

    Returns:
        List of historical topic entries

    Raises:
        HTTPException: If topic not found
    """
    # Get the topic to find its external_id
    topic = db.query(Topic).filter(Topic.id == topic_id).first()

    if not topic:
        raise HTTPException(status_code=404, detail=f"Topic {topic_id} not found")

    # Calculate time threshold
    threshold = datetime.now() - timedelta(hours=hours)

    # Get historical entries with same external_id
    history = (
        db.query(Topic)
        .filter(
            Topic.external_id == topic.external_id,
            Topic.fetch_time >= threshold
        )
        .order_by(desc(Topic.fetch_time))
        .all()
    )

    return [TopicResponse.from_orm(t) for t in history]


@router.get("/search/{query}", response_model=TopicListResponse)
async def search_topics(
    query: str,
    platform: Optional[str] = Query(None, description="Filter by platform"),
    limit: int = Query(20, ge=1, le=50, description="Number of results"),
    db: Session = Depends(get_db)
):
    """Search topics by title.

    Performs case-insensitive partial match on topic titles.

    Args:
        query: Search query string
        platform: Optional platform filter
        limit: Maximum number of results
        db: Database session

    Returns:
        TopicListResponse with matching topics
    """
    # Build query
    search_query = db.query(Topic).filter(Topic.title.ilike(f"%{query}%"))

    if platform:
        search_query = search_query.join(Platform).filter(Platform.name == platform)

    # Get results
    topics = (
        search_query.order_by(desc(Topic.fetch_time))
        .limit(limit)
        .all()
    )

    total = search_query.count()

    return TopicListResponse(
        items=[TopicResponse.from_orm(t) for t in topics],
        total=total,
        limit=limit,
        offset=0
    )


@router.get("/stats/trending", response_model=dict)
async def get_trending_topics(
    platform: Optional[str] = Query(None, description="Filter by platform"),
    hours: int = Query(24, ge=1, le=72, description="Time window in hours"),
    limit: int = Query(10, ge=1, le=50, description="Number of results"),
    db: Session = Depends(get_db)
):
    """Get trending topics based on frequency of appearance.

    Topics that appear most frequently in the given time window
    are considered trending.

    Args:
        platform: Optional platform filter
        hours: Time window in hours
        limit: Number of trending topics to return
        db: Database session

    Returns:
        Dictionary with trending topics and their appearance counts
    """
    threshold = datetime.now() - timedelta(hours=hours)

    # Build base query
    query = db.query(
        Topic.external_id,
        Topic.title,
        func.count(Topic.id).label("appearance_count")
    ).filter(Topic.fetch_time >= threshold)

    if platform:
        query = query.join(Platform).filter(Platform.name == platform)

    # Group by external_id and count appearances
    trending = (
        query.group_by(Topic.external_id, Topic.title)
        .order_by(desc("appearance_count"))
        .limit(limit)
        .all()
    )

    return {
        "trending": [
            {
                "external_id": t.external_id,
                "title": t.title,
                "appearance_count": t.appearance_count
            }
            for t in trending
        ],
        "time_window_hours": hours,
        "total": len(trending)
    }
