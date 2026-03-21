"""Dependency injection for FastAPI endpoints."""

from typing import AsyncGenerator, Generator
from contextlib import contextmanager

from fastapi import Depends
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from core.database import init_engine, get_session, init_db
from core.queue import SQLiteQueue
from core.cache import FileCache
from web.backend.app.config import get_settings, Settings


# Global instances (initialized during startup)
_engine = None
_queue: SQLiteQueue | None = None
_cache: FileCache | None = None


def init_dependencies(settings: Settings) -> None:
    """Initialize global dependency instances.

    This function should be called during application startup.

    Args:
        settings: Application settings
    """
    global _engine, _queue, _cache

    # Initialize database engine
    db_path = settings.database_url.replace("sqlite:///", "")
    _engine = init_engine(db_path)
    init_db(_engine)

    # Initialize queue
    queue_path = settings.queue_url.replace("sqlite:///", "")
    _queue = SQLiteQueue(queue_path)

    # Initialize cache
    _cache = FileCache(settings.cache_dir)


def close_dependencies() -> None:
    """Clean up global dependency instances.

    This function should be called during application shutdown.
    """
    global _engine, _queue, _cache

    if _queue:
        _queue.close()
        _queue = None

    if _cache:
        _cache = None

    if _engine:
        _engine.dispose()
        _engine = None


async def get_db() -> AsyncGenerator[Session, None]:
    """Get database session for dependency injection.

    Yields:
        SQLAlchemy Session instance

    Example:
        @router.get("/")
        async def get_items(db: Session = Depends(get_db)):
            ...
    """
    if _engine is None:
        raise RuntimeError("Database not initialized. Call init_dependencies() first.")

    session = get_session(_engine)
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


@contextmanager
def get_db_context() -> Generator[Session, None, None]:
    """Get database session as a context manager.

    Useful for non-async contexts like background jobs.

    Yields:
        SQLAlchemy Session instance
    """
    if _engine is None:
        raise RuntimeError("Database not initialized. Call init_dependencies() first.")

    session = get_session(_engine)
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


async def get_queue() -> SQLiteQueue:
    """Get queue instance for dependency injection.

    Returns:
        SQLiteQueue instance

    Example:
        @router.post("/task")
        async def create_task(queue: SQLiteQueue = Depends(get_queue)):
            ...
    """
    if _queue is None:
        raise RuntimeError("Queue not initialized. Call init_dependencies() first.")
    return _queue


def get_queue_sync() -> SQLiteQueue:
    """Get queue instance synchronously.

    Useful for non-async contexts like background jobs.

    Returns:
        SQLiteQueue instance
    """
    if _queue is None:
        raise RuntimeError("Queue not initialized. Call init_dependencies() first.")
    return _queue


async def get_cache() -> FileCache:
    """Get cache instance for dependency injection.

    Returns:
        FileCache instance

    Example:
        @router.get("/")
        async def get_items(cache: FileCache = Depends(get_cache)):
            ...
    """
    if _cache is None:
        raise RuntimeError("Cache not initialized. Call init_dependencies() first.")
    return _cache


def get_cache_sync() -> FileCache:
    """Get cache instance synchronously.

    Useful for non-async contexts like background jobs.

    Returns:
        FileCache instance
    """
    if _cache is None:
        raise RuntimeError("Cache not initialized. Call init_dependencies() first.")
    return _cache


# Type alias for common dependency signature
CommonDeps = tuple[Session, SQLiteQueue, FileCache]


async def get_common_deps(
    db: Session = Depends(get_db),
    queue: SQLiteQueue = Depends(get_queue),
    cache: FileCache = Depends(get_cache),
) -> CommonDeps:
    """Get all common dependencies at once.

    Returns:
        Tuple of (db, queue, cache)

    Example:
        @router.get("/")
        async def get_items(deps: CommonDeps = Depends(get_common_deps)):
            db, queue, cache = deps
            ...
    """
    return db, queue, cache
