"""Platforms API endpoints."""

from typing import List, Optional
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from sqlalchemy import desc, func

from core.models import Platform, Topic
from platforms.discovery import discover_spiders, list_platforms
from web.backend.app.dependencies import get_db, get_queue, get_cache
from web.backend.app.schemas import (
    PlatformResponse,
    PlatformSummary,
    TopicResponse,
    TopicListResponse,
    FetchResponse
)
from web.backend.app.services.fetcher import FetchService
from core.cache import FileCache
from core.queue import SQLiteQueue

router = APIRouter()


@router.get("/", response_model=List[PlatformSummary])
async def get_platforms(
    active_only: bool = True,
    db: Session = Depends(get_db),
    cache: FileCache = Depends(get_cache)
):
    """Get all available platforms.

    Args:
        active_only: If True, only return active platforms
        db: Database session
        cache: Cache manager

    Returns:
        List of platform summaries
    """
    cache_key = f"platforms:active_only:{active_only}"

    # Try cache
    cached = cache.get(cache_key)
    if cached:
        return [PlatformSummary(**p) for p in cached]

    # Build query
    query = db.query(Platform)
    if active_only:
        query = query.filter(Platform.is_active == True)

    platforms = query.order_by(Platform.name).all()

    result = [
        PlatformSummary(
            id=p.id,
            name=p.name,
            display_name=p.display_name,
            is_active=p.is_active
        )
        for p in platforms
    ]

    # Cache for 5 minutes
    cache.set(cache_key, [r.model_dump(mode="json") for r in result], ttl=300)

    return result


@router.get("/discovered", response_model=dict)
async def get_discovered_platforms():
    """Get platforms discovered from spider modules.

    Returns platforms that have spider implementations
    but may not be registered in the database yet.

    Returns:
        Dictionary with discovered platform names and display names
    """
    platforms = list_platforms()
    return {
        "platforms": [
            {"name": name, "display_name": display_name}
            for name, display_name in platforms.items()
        ],
        "count": len(platforms)
    }


@router.get("/{name}", response_model=PlatformResponse)
async def get_platform(
    name: str,
    db: Session = Depends(get_db),
    cache: FileCache = Depends(get_cache)
):
    """Get detailed information about a specific platform.

    Args:
        name: Platform name (e.g., 'weibo', 'zhihu')
        db: Database session
        cache: Cache manager

    Returns:
        Platform details

    Raises:
        HTTPException: If platform not found
    """
    cache_key = f"platform:{name}"

    # Try cache
    cached = cache.get(cache_key)
    if cached:
        return PlatformResponse(**cached)

    platform = db.query(Platform).filter(Platform.name == name).first()

    if not platform:
        raise HTTPException(status_code=404, detail=f"Platform '{name}' not found")

    response = PlatformResponse.model_validate(platform)

    # Cache for 10 minutes
    cache.set(cache_key, response.model_dump(mode="json"), ttl=600)

    return response


@router.get("/{name}/topics", response_model=TopicListResponse)
async def get_platform_topics(
    name: str,
    limit: int = 50,
    offset: int = 0,
    hours: Optional[int] = None,
    db: Session = Depends(get_db),
    cache: FileCache = Depends(get_cache)
):
    """Get topics for a specific platform.

    Args:
        name: Platform name
        limit: Maximum number of topics (default 50)
        offset: Pagination offset
        hours: Only return topics from last N hours
        db: Database session
        cache: Cache manager

    Returns:
        Paginated list of topics

    Raises:
        HTTPException: If platform not found
    """
    # Verify platform exists
    platform = db.query(Platform).filter(Platform.name == name).first()
    if not platform:
        raise HTTPException(status_code=404, detail=f"Platform '{name}' not found")

    cache_key = f"platform:{name}:topics:{limit}:{offset}:{hours}"

    # Try cache
    cached = cache.get(cache_key)
    if cached:
        return TopicListResponse(**cached)

    # Build query
    query = db.query(Topic).filter(Topic.platform_id == platform.id)

    if hours:
        threshold = datetime.now() - timedelta(hours=hours)
        query = query.filter(Topic.fetch_time >= threshold)

    # Get total count
    total = query.count()

    # Get paginated results
    topics = (
        query.order_by(desc(Topic.fetch_time), Topic.rank)
        .offset(offset)
        .limit(limit)
        .all()
    )

    response = TopicListResponse(
        items=[TopicResponse.from_orm(t) for t in topics],
        total=total,
        limit=limit,
        offset=offset
    )

    # Cache for 2 minutes (shorter for frequently changing data)
    cache.set(cache_key, response.model_dump(mode="json"), ttl=120)

    return response


@router.post("/{name}/fetch", response_model=FetchResponse)
async def trigger_fetch(
    name: str,
    background_tasks: BackgroundTasks,
    priority: int = 0,
    db: Session = Depends(get_db),
    queue: SQLiteQueue = Depends(get_queue)
):
    """Manually trigger a fetch for a specific platform.

    Creates a fetch task in the queue. The task will be processed
    by the background scheduler.

    Args:
        name: Platform name to fetch
        background_tasks: FastAPI background tasks
        priority: Task priority (higher = more urgent)
        db: Database session
        queue: Task queue

    Returns:
        FetchResponse with task information

    Raises:
        HTTPException: If platform not found or not active
    """
    # Verify platform exists and is active
    platform = db.query(Platform).filter(Platform.name == name).first()

    if not platform:
        raise HTTPException(status_code=404, detail=f"Platform '{name}' not found")

    if not platform.is_active:
        raise HTTPException(
            status_code=400,
            detail=f"Platform '{name}' is not active"
        )

    # Check if spider exists
    spiders = discover_spiders()
    if name not in spiders:
        raise HTTPException(
            status_code=400,
            detail=f"No spider implementation found for '{name}'"
        )

    # Add fetch task to queue
    task_id = queue.enqueue(
        task_type="fetch_platform",
        payload={"platform": name},
        priority=priority
    )

    return FetchResponse(
        success=True,
        message=f"Fetch task queued for '{name}'",
        task_id=task_id,
        platform=name
    )


@router.post("/fetch-all", response_model=FetchResponse)
async def trigger_fetch_all(
    background_tasks: BackgroundTasks,
    priority: int = 0,
    db: Session = Depends(get_db),
    queue: SQLiteQueue = Depends(get_queue)
):
    """Trigger fetch for all active platforms.

    Creates fetch tasks for all active platforms in the queue.

    Args:
        background_tasks: FastAPI background tasks
        priority: Task priority
        db: Database session
        queue: Task queue

    Returns:
        FetchResponse with summary information
    """
    # Get all active platforms
    platforms = db.query(Platform).filter(Platform.is_active == True).all()

    if not platforms:
        return FetchResponse(
            success=False,
            message="No active platforms found",
            task_id=None,
            platform=None
        )

    # Add fetch tasks for each platform
    task_count = 0
    for platform in platforms:
        queue.enqueue(
            task_type="fetch_platform",
            payload={"platform": platform.name},
            priority=priority
        )
        task_count += 1

    return FetchResponse(
        success=True,
        message=f"Fetch tasks queued for {task_count} platforms",
        task_id=None,
        platform=None
    )


@router.get("/{name}/stats", response_model=dict)
async def get_platform_stats(
    name: str,
    db: Session = Depends(get_db)
):
    """Get statistics for a specific platform.

    Args:
        name: Platform name
        db: Database session

    Returns:
        Platform statistics

    Raises:
        HTTPException: If platform not found
    """
    platform = db.query(Platform).filter(Platform.name == name).first()
    if not platform:
        raise HTTPException(status_code=404, detail=f"Platform '{name}' not found")

    # Calculate stats
    total_topics = db.query(Topic).filter(Topic.platform_id == platform.id).count()

    last_24h = datetime.now() - timedelta(hours=24)
    topics_24h = (
        db.query(Topic)
        .filter(Topic.platform_id == platform.id, Topic.fetch_time >= last_24h)
        .count()
    )

    last_7d = datetime.now() - timedelta(days=7)
    topics_7d = (
        db.query(Topic)
        .filter(Topic.platform_id == platform.id, Topic.fetch_time >= last_7d)
        .count()
    )

    latest_fetch = (
        db.query(Topic)
        .filter(Topic.platform_id == platform.id)
        .order_by(desc(Topic.fetch_time))
        .first()
    )

    return {
        "platform": {
            "id": platform.id,
            "name": platform.name,
            "display_name": platform.display_name
        },
        "total_topics": total_topics,
        "topics_last_24h": topics_24h,
        "topics_last_7d": topics_7d,
        "latest_fetch": latest_fetch.fetch_time if latest_fetch else None,
        "last_fetch_status": platform.last_fetch_status
    }
