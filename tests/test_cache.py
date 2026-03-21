"""Tests for FileCache"""

import json
import time
import threading
import pytest
from pathlib import Path

from core.cache import FileCache


class TestFileCache:
    """FileCache tests"""

    @pytest.fixture
    def cache(self, tmp_path):
        """Create temporary cache instance"""
        cache_dir = tmp_path / "cache"
        return FileCache(str(cache_dir))

    def test_init_creates_directories(self, tmp_path):
        """Initialization creates cache and lock directories"""
        cache_dir = tmp_path / "test_cache"
        lock_dir = cache_dir / ".locks"

        FileCache(str(cache_dir))

        assert cache_dir.exists()
        assert lock_dir.exists()

    def test_sanitize_key(self, cache):
        """Key sanitization replaces / and : with _"""
        assert cache._sanitize_key("key/with/slashes") == "key_with_slashes"
        assert cache._sanitize_key("key:with:colons") == "key_with_colons"
        assert cache._sanitize_key("key/with:both") == "key_with_both"
        assert cache._sanitize_key("normal_key") == "normal_key"

    def test_get_path(self, cache, tmp_path):
        """get_path returns correct file path"""
        path = cache._get_path("test_key")
        expected = tmp_path / "cache" / "test_key.json"
        assert path == expected

    def test_get_lock_path(self, cache, tmp_path):
        """get_lock_path returns correct lock file path"""
        path = cache._get_lock_path("test_key")
        expected = tmp_path / "cache" / ".locks" / "test_key.lock"
        assert path == expected

    def test_set_and_get(self, cache):
        """Basic set and get operations"""
        cache.set("key1", "value1")
        assert cache.get("key1") == "value1"

        # Test different value types
        cache.set("key2", {"nested": "dict"})
        assert cache.get("key2") == {"nested": "dict"}

        cache.set("key3", [1, 2, 3])
        assert cache.get("key3") == [1, 2, 3]

        cache.set("key4", 123)
        assert cache.get("key4") == 123

    def test_get_nonexistent_key(self, cache):
        """get returns None for non-existent key"""
        assert cache.get("nonexistent") is None

    def test_delete(self, cache):
        """delete removes cache entry"""
        cache.set("key1", "value1")
        assert cache.get("key1") == "value1"

        cache.delete("key1")
        assert cache.get("key1") is None

    def test_delete_nonexistent_key(self, cache):
        """delete does not raise for non-existent key"""
        cache.delete("nonexistent")  # Should not raise

    def test_clear(self, cache):
        """clear removes all cache entries"""
        cache.set("key1", "value1")
        cache.set("key2", "value2")
        cache.set("key3", "value3")

        cache.clear()

        assert cache.get("key1") is None
        assert cache.get("key2") is None
        assert cache.get("key3") is None

    def test_ttl_expiration(self, cache):
        """Cache entries expire after TTL"""
        # Set with 0.1 second TTL
        cache.set("key1", "value1", ttl=0.1)
        assert cache.get("key1") == "value1"

        # Wait for expiration
        time.sleep(0.2)
        assert cache.get("key1") is None

    def test_ttl_default(self, cache, tmp_path):
        """Default TTL is 300 seconds"""
        cache.set("key1", "value1")

        cache_file = cache._get_path("key1")
        with open(cache_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        # Check that expire_at is approximately 300 seconds from created_at
        ttl = data["expire_at"] - data["created_at"]
        assert ttl == 300

    def test_custom_ttl(self, cache, tmp_path):
        """Custom TTL is respected"""
        cache.set("key1", "value1", ttl=600)

        cache_file = cache._get_path("key1")
        with open(cache_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        ttl = data["expire_at"] - data["created_at"]
        assert ttl == 600

    def test_cache_file_format(self, cache, tmp_path):
        """Cache file has correct JSON format"""
        cache.set("key1", {"test": "value"}, ttl=300)

        cache_file = cache._get_path("key1")
        with open(cache_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        assert "value" in data
        assert "expire_at" in data
        assert "created_at" in data
        assert data["value"] == {"test": "value"}
        assert isinstance(data["expire_at"], float)
        assert isinstance(data["created_at"], float)

    def test_corrupted_cache_file(self, cache):
        """Corrupted cache file returns None and is cleaned up"""
        cache_path = cache._get_path("corrupted")
        cache_path.parent.mkdir(parents=True, exist_ok=True)

        # Write invalid JSON
        with open(cache_path, "w") as f:
            f.write("not valid json")

        assert cache.get("corrupted") is None
        # File should be deleted
        assert not cache_path.exists()

    def test_key_with_special_characters(self, cache):
        """Keys with / and : are handled correctly"""
        cache.set("path/to/key", "value1")
        cache.set("http://example.com", "value2")

        assert cache.get("path/to/key") == "value1"
        assert cache.get("http://example.com") == "value2"

    def test_overwrite_existing_key(self, cache):
        """Setting same key overwrites previous value"""
        cache.set("key1", "value1")
        cache.set("key1", "value2")

        assert cache.get("key1") == "value2"


class TestFileCacheConcurrency:
    """FileCache concurrency tests"""

    @pytest.fixture
    def cache(self, tmp_path):
        """Create temporary cache instance"""
        cache_dir = tmp_path / "cache"
        return FileCache(str(cache_dir))

    def test_concurrent_set_get(self, cache):
        """Concurrent set and get operations"""
        results = {}
        errors = []

        def setter(key, value):
            try:
                cache.set(key, value)
            except Exception as e:
                errors.append(f"setter error: {e}")

        def getter(key, result_dict):
            try:
                # Small delay to allow setter to run
                time.sleep(0.01)
                result_dict[key] = cache.get(key)
            except Exception as e:
                errors.append(f"getter error: {e}")

        threads = []

        # Create threads for setting values
        for i in range(10):
            t = threading.Thread(target=setter, args=(f"key{i}", f"value{i}"))
            threads.append(t)

        # Create threads for getting values
        results_lock = threading.Lock()
        results_dict = {}

        def safe_getter(key):
            val = cache.get(key)
            with results_lock:
                results_dict[key] = val

        for i in range(10):
            t = threading.Thread(target=safe_getter, args=(f"key{i}",))
            threads.append(t)

        # Start all threads
        for t in threads:
            t.start()

        # Wait for all to complete
        for t in threads:
            t.join()

        # Check no errors occurred
        assert len(errors) == 0, f"Errors occurred: {errors}"

        # Verify all values were set
        for i in range(10):
            assert cache.get(f"key{i}") == f"value{i}"

    def test_concurrent_same_key_access(self, cache):
        """Multiple threads accessing the same key"""
        counter = {"success": 0}
        lock = threading.Lock()

        def increment_counter():
            try:
                cache.set("counter", "value")
                val = cache.get("counter")
                if val == "value":
                    with lock:
                        counter["success"] += 1
            except Exception:
                pass

        threads = [threading.Thread(target=increment_counter) for _ in range(20)]

        for t in threads:
            t.start()

        for t in threads:
            t.join()

        # All operations should complete without errors
        assert counter["success"] == 20

    def test_concurrent_clear_and_access(self, cache):
        """Clear while other threads are accessing"""
        errors = []

        def setter():
            try:
                for i in range(50):
                    cache.set(f"key{i}", f"value{i}")
                    time.sleep(0.001)
            except Exception as e:
                errors.append(f"setter: {e}")

        def clearer():
            try:
                time.sleep(0.01)  # Let some sets happen first
                cache.clear()
            except Exception as e:
                errors.append(f"clearer: {e}")

        threads = [
            threading.Thread(target=setter),
            threading.Thread(target=clearer),
            threading.Thread(target=setter),
        ]

        for t in threads:
            t.start()

        for t in threads:
            t.join()

        # No errors should occur
        assert len(errors) == 0, f"Errors: {errors}"

    def test_concurrent_delete_and_get(self, cache):
        """Delete while other threads are getting"""
        cache.set("shared_key", "shared_value")
        errors = []

        def deleter():
            try:
                for _ in range(10):
                    cache.delete("shared_key")
                    time.sleep(0.005)
            except Exception as e:
                errors.append(f"deleter: {e}")

        def getter():
            try:
                for _ in range(10):
                    cache.get("shared_key")
                    time.sleep(0.005)
            except Exception as e:
                errors.append(f"getter: {e}")

        def setter():
            try:
                for _ in range(10):
                    cache.set("shared_key", "shared_value")
                    time.sleep(0.005)
            except Exception as e:
                errors.append(f"setter: {e}")

        threads = [
            threading.Thread(target=deleter),
            threading.Thread(target=getter),
            threading.Thread(target=setter),
            threading.Thread(target=getter),
        ]

        for t in threads:
            t.start()

        for t in threads:
            t.join()

        # No errors should occur
        assert len(errors) == 0, f"Errors: {errors}"
