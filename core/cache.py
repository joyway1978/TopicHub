"""Local file cache implementation using filelock for cross-platform locking.

This module provides a FileCache class that stores cache data in JSON files
with TTL support and cross-platform file locking via filelock library.
"""

import hashlib
import json
import logging
import time
from pathlib import Path
from typing import Any, Optional

from filelock import FileLock, Timeout

logger = logging.getLogger(__name__)


class FileCache:
    """File-based cache with TTL and cross-platform file locking.

    Attributes:
        cache_dir: Directory to store cache files
        lock_dir: Directory to store lock files
    """

    def __init__(self, cache_dir: str = "data/cache"):
        """Initialize FileCache.

        Args:
            cache_dir: Directory to store cache files. Defaults to "data/cache".
        """
        self.cache_dir = Path(cache_dir)
        self.lock_dir = self.cache_dir / ".locks"

        # Ensure directories exist
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.lock_dir.mkdir(parents=True, exist_ok=True)

    def _sanitize_key(self, key: str) -> str:
        """Sanitize key for safe filename usage.

        Uses SHA256 hash to convert key to a safe filename, preventing
        path traversal attacks regardless of key content.

        Args:
            key: Original cache key.

        Returns:
            Sanitized key safe for use as filename (32-char hex hash).
        """
        return hashlib.sha256(key.encode('utf-8')).hexdigest()[:32]

    def _get_path(self, key: str) -> Path:
        """Get cache file path for key.

        Args:
            key: Cache key.

        Returns:
            Path to cache file.
        """
        safe_key = self._sanitize_key(key)
        return self.cache_dir / f"{safe_key}.json"

    def _get_lock_path(self, key: str) -> Path:
        """Get lock file path for key.

        Args:
            key: Cache key.

        Returns:
            Path to lock file.
        """
        safe_key = self._sanitize_key(key)
        return self.lock_dir / f"{safe_key}.lock"

    def get(self, key: str) -> Optional[Any]:
        """Get value from cache.

        Returns None if key doesn't exist or has expired.
        Cleans up expired or corrupted cache files.

        Args:
            key: Cache key.

        Returns:
            Cached value or None if not found/expired.
        """
        cache_path = self._get_path(key)
        lock_path = self._get_lock_path(key)

        if not cache_path.exists():
            return None

        try:
            with FileLock(str(lock_path), timeout=5):
                try:
                    with open(cache_path, "r", encoding="utf-8") as f:
                        data = json.load(f)

                    expire_at = data.get("expire_at")
                    if expire_at is None:
                        return None

                    if time.time() > expire_at:
                        # Cache expired, clean up
                        self.delete(key)
                        return None

                    return data.get("value")

                except (json.JSONDecodeError, KeyError, IOError):
                    # Corrupted cache file, clean up
                    self.delete(key)
                    return None

        except Timeout:
            # Lock timeout, return None
            return None

    def set(self, key: str, value: Any, ttl: int = 300) -> bool:
        """Set value in cache with TTL.

        Args:
            key: Cache key.
            value: Value to cache (must be JSON serializable).
            ttl: Time to live in seconds. Defaults to 300 (5 minutes).

        Returns:
            True if cache was set successfully, False otherwise (e.g., lock timeout).
        """
        cache_path = self._get_path(key)
        lock_path = self._get_lock_path(key)

        now = time.time()
        data = {
            "value": value,
            "expire_at": now + ttl,
            "created_at": now,
        }

        try:
            with FileLock(str(lock_path), timeout=5):
                with open(cache_path, "w", encoding="utf-8") as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
                return True
        except Timeout:
            # Lock timeout, log warning and return False
            logger.warning(f"Cache set timeout for key: {key}")
            return False

    def delete(self, key: str) -> None:
        """Delete cache entry.

        Args:
            key: Cache key to delete.
        """
        cache_path = self._get_path(key)
        lock_path = self._get_lock_path(key)

        try:
            with FileLock(str(lock_path), timeout=5):
                if cache_path.exists():
                    cache_path.unlink()
        except Timeout:
            # Lock timeout, try to delete without lock
            try:
                if cache_path.exists():
                    cache_path.unlink()
            except OSError:
                pass

    def clear(self) -> int:
        """Clear all cache entries.

        Removes all cache files and their corresponding lock files.
        Collects files first to avoid race conditions during iteration.

        Returns:
            Number of cache files deleted.
        """
        count = 0

        # Collect all files first to avoid race conditions during iteration
        cache_files = list(self.cache_dir.glob("*.json"))
        lock_files = list(self.lock_dir.glob("*.lock"))

        # Delete cache files
        for cache_file in cache_files:
            try:
                cache_file.unlink()
                count += 1
            except OSError:
                pass

        # Clean up orphaned lock files
        for lock_file in lock_files:
            try:
                lock_file.unlink()
            except OSError:
                pass

        return count
