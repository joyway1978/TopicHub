"""APScheduler configuration and background task management."""

import asyncio
import logging
from datetime import datetime
from typing import Optional

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger

from web.backend.app.config import get_settings
from web.backend.app.dependencies import get_db_context, get_queue_sync, get_cache_sync
from web.backend.app.services.fetcher import FetchService
from platforms.discovery import discover_spiders

# Configure logging
logger = logging.getLogger(__name__)

# Global scheduler instance
_scheduler: Optional[AsyncIOScheduler] = None


def get_scheduler() -> Optional[AsyncIOScheduler]:
    """Get the global scheduler instance.

    Returns:
        The scheduler instance or None if not initialized
    """
    return _scheduler


def init_scheduler() -> AsyncIOScheduler:
    """Initialize and configure the APScheduler.

    Returns:
        Configured AsyncIOScheduler instance
    """
    global _scheduler

    if _scheduler is not None:
        return _scheduler

    settings = get_settings()

    _scheduler = AsyncIOScheduler()

    if settings.scheduler_enabled:
        # Register scheduled jobs
        _scheduler.add_job(
            scheduled_fetch_all,
            trigger=IntervalTrigger(minutes=settings.fetch_interval_minutes),
            id="fetch_all",
            name="Queue fetch tasks for all platforms",
            replace_existing=True
        )

        _scheduler.add_job(
            process_task_queue,
            trigger=IntervalTrigger(seconds=settings.queue_process_interval_seconds),
            id="process_queue",
            name="Process pending tasks in queue",
            replace_existing=True
        )

        _scheduler.add_job(
            scheduled_cleanup,
            trigger=CronTrigger(
                hour=settings.cleanup_cron_hour,
                minute=settings.cleanup_cron_minute
            ),
            id="cleanup",
            name="Clean up old data",
            replace_existing=True
        )

        _scheduler.add_job(
            requeue_stuck_tasks,
            trigger=IntervalTrigger(minutes=10),
            id="requeue_stuck",
            name="Requeue stuck processing tasks",
            replace_existing=True
        )

        logger.info("Scheduler initialized with %d jobs", len(_scheduler.get_jobs()))
    else:
        logger.info("Scheduler is disabled")

    return _scheduler


def start_scheduler() -> None:
    """Start the scheduler if it's initialized and not running."""
    global _scheduler

    if _scheduler is None:
        _scheduler = init_scheduler()

    if _scheduler and not _scheduler.running:
        _scheduler.start()
        logger.info("Scheduler started")


def stop_scheduler() -> None:
    """Stop the scheduler if it's running."""
    global _scheduler

    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped")


def reset_scheduler() -> None:
    """Reset the scheduler to None.

    This is useful for testing to ensure a fresh scheduler instance.
    """
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
    _scheduler = None


def pause_scheduler() -> None:
    """Pause all job execution."""
    global _scheduler

    if _scheduler:
        _scheduler.pause()
        logger.info("Scheduler paused")


def resume_scheduler() -> None:
    """Resume job execution."""
    global _scheduler

    if _scheduler:
        _scheduler.resume()
        logger.info("Scheduler resumed")


async def scheduled_fetch_all() -> None:
    """Scheduled job: Queue fetch tasks for all active platforms.

    This job runs periodically to add fetch tasks for all active
    platforms to the task queue.
    """
    logger.debug("Running scheduled_fetch_all")

    try:
        with get_db_context() as db:
            queue = get_queue_sync()
            fetch_service = FetchService(db, queue)

            # Get all active platforms
            from core.models import Platform
            platforms = db.query(Platform).filter(Platform.is_active == True).all()

            task_count = 0
            for platform in platforms:
                # Check if there's already a pending fetch for this platform
                # This is a simple deduplication strategy
                task_id = queue.enqueue(
                    task_type="fetch_platform",
                    payload={"platform": platform.name},
                    priority=0
                )
                if task_id:
                    task_count += 1
                    logger.debug("Queued fetch task for %s (task_id=%s)", platform.name, task_id)

            logger.info("Scheduled fetch_all: queued %d tasks", task_count)

    except Exception as e:
        logger.error("Error in scheduled_fetch_all: %s", e)


async def process_task_queue() -> None:
    """Scheduled job: Process pending tasks in the queue.

    This job runs frequently to process tasks from the queue.
    It handles fetch requests and other background tasks.
    """
    logger.debug("Running process_task_queue")

    try:
        queue = get_queue_sync()
        cache = get_cache_sync()

        # Process up to 5 tasks per run to avoid blocking
        processed = 0
        max_tasks = 5

        while processed < max_tasks:
            task = queue.dequeue(task_types=["fetch_platform"])

            if not task:
                break

            try:
                await _process_task(task, queue, cache)
                processed += 1
            except Exception as e:
                logger.error("Error processing task %s: %s", task.get("id"), e)
                queue.complete(task["id"], success=False, error=str(e))

        if processed > 0:
            logger.info("Processed %d tasks from queue", processed)

    except Exception as e:
        logger.error("Error in process_task_queue: %s", e)


async def _process_task(task: dict, queue, cache) -> None:
    """Process a single task from the queue.

    Args:
        task: Task data from queue
        queue: Queue instance
        cache: Cache instance
    """
    task_id = task["id"]
    task_type = task["task_type"]
    payload = task["payload"]

    logger.debug("Processing task %s (type=%s)", task_id, task_type)

    if task_type == "fetch_platform":
        platform_name = payload.get("platform")

        if not platform_name:
            queue.complete(task_id, success=False, error="Missing platform in payload")
            return

        # Check if spider exists
        spiders = discover_spiders()
        if platform_name not in spiders:
            queue.complete(
                task_id,
                success=False,
                error=f"Spider not found for platform: {platform_name}"
            )
            return

        # Perform the fetch
        with get_db_context() as db:
            fetch_service = FetchService(db, queue)
            result = await fetch_service.fetch_platform(platform_name)

            if result.success:
                queue.complete(task_id, success=True)
                logger.info(
                    "Fetch completed for %s: %d topics",
                    platform_name, result.count
                )
            else:
                queue.complete(task_id, success=False, error=result.error)
                logger.warning(
                    "Fetch failed for %s: %s",
                    platform_name, result.error
                )
    else:
        # Unknown task type
        queue.complete(task_id, success=False, error=f"Unknown task type: {task_type}")


async def scheduled_cleanup() -> None:
    """Scheduled job: Clean up old data.

    Runs daily to remove old topics and completed queue tasks.
    """
    logger.info("Running scheduled_cleanup")

    try:
        settings = get_settings()

        # Clean up queue
        queue = get_queue_sync()
        removed_tasks = queue.cleanup(days=settings.queue_retention_days)
        logger.info("Cleaned up %d old queue tasks", removed_tasks)

        # Clean up old topics from database
        with get_db_context() as db:
            from core.models import Topic
            from datetime import timedelta

            threshold = datetime.now() - timedelta(days=settings.data_retention_days)

            deleted = (
                db.query(Topic)
                .filter(Topic.fetch_time < threshold)
                .delete(synchronize_session=False)
            )
            db.commit()

            logger.info("Cleaned up %d old topics", deleted)

        # Clear cache
        cache = get_cache_sync()
        cache.clear()
        logger.info("Cache cleared")

    except Exception as e:
        logger.error("Error in scheduled_cleanup: %s", e)


async def requeue_stuck_tasks() -> None:
    """Scheduled job: Requeue tasks stuck in processing state.

    Tasks that have been in 'processing' state for too long
    (e.g., due to a crash) are reset to 'pending'.
    """
    logger.debug("Running requeue_stuck_tasks")

    try:
        queue = get_queue_sync()
        requeued = queue.requeue_processing_tasks(timeout_minutes=30)

        if requeued > 0:
            logger.info("Requeued %d stuck tasks", requeued)

    except Exception as e:
        logger.error("Error in requeue_stuck_tasks: %s", e)
