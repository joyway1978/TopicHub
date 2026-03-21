"""Unit tests for SQLiteQueue implementation."""

import os
import sqlite3
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pytest

from core.queue import SQLiteQueue


class TestSQLiteQueueBasic:
    """Basic functionality tests for SQLiteQueue."""

    @pytest.fixture
    def temp_db(self):
        """Create a temporary database for testing."""
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            db_path = f.name
        yield db_path
        # Cleanup
        if os.path.exists(db_path):
            os.unlink(db_path)

    @pytest.fixture
    def queue(self, temp_db):
        """Create a queue instance with temporary database."""
        q = SQLiteQueue(db_path=temp_db)
        yield q
        q.close()

    def test_init_creates_database(self, temp_db):
        """Test that initialization creates the database file."""
        # Create queue to initialize database
        queue = SQLiteQueue(db_path=temp_db)
        queue.close()

        assert os.path.exists(temp_db)
        # Verify table structure
        conn = sqlite3.connect(temp_db)
        cursor = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='tasks'"
        )
        assert cursor.fetchone() is not None
        conn.close()

    def test_init_creates_indexes(self, temp_db):
        """Test that initialization creates required indexes."""
        # Create queue to initialize database
        queue = SQLiteQueue(db_path=temp_db)
        queue.close()

        conn = sqlite3.connect(temp_db)
        cursor = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='index' AND name LIKE 'idx_tasks%'"
        )
        indexes = [row[0] for row in cursor.fetchall()]
        conn.close()

        assert "idx_tasks_status_scheduled" in indexes
        assert "idx_tasks_type" in indexes
        assert "idx_tasks_priority_created" in indexes

    def test_enqueue_returns_task_id(self, queue):
        """Test that enqueue returns a valid task ID."""
        task_id = queue.enqueue("test_task", {"key": "value"})
        assert isinstance(task_id, int)
        assert task_id > 0

    def test_enqueue_stores_task(self, queue):
        """Test that enqueue actually stores the task."""
        task_id = queue.enqueue("test_task", {"key": "value"}, priority=5)

        task = queue.get_task(task_id)
        assert task is not None
        assert task["task_type"] == "test_task"
        assert task["payload"] == {"key": "value"}
        assert task["priority"] == 5
        assert task["status"] == "pending"

    def test_dequeue_returns_task(self, queue):
        """Test that dequeue returns a task."""
        queue.enqueue("test_task", {"data": "test"})

        task = queue.dequeue()
        assert task is not None
        assert task["task_type"] == "test_task"
        assert task["payload"] == {"data": "test"}

    def test_dequeue_marks_processing(self, queue):
        """Test that dequeue marks task as processing."""
        task_id = queue.enqueue("test_task", {})

        queue.dequeue()

        task = queue.get_task(task_id)
        assert task["status"] == "processing"
        assert task["processed_at"] is not None

    def test_dequeue_returns_none_when_empty(self, queue):
        """Test that dequeue returns None when queue is empty."""
        task = queue.dequeue()
        assert task is None

    def test_dequeue_filters_by_type(self, queue):
        """Test that dequeue filters by task type."""
        queue.enqueue("type_a", {"data": "a"})
        queue.enqueue("type_b", {"data": "b"})

        task = queue.dequeue(["type_a"])
        assert task is not None
        assert task["task_type"] == "type_a"

    def test_complete_success(self, queue):
        """Test marking task as completed successfully."""
        task_id = queue.enqueue("test_task", {})
        queue.dequeue()

        result = queue.complete(task_id, success=True)

        assert result is True
        task = queue.get_task(task_id)
        assert task["status"] == "completed"

    def test_complete_failure_with_retry(self, queue):
        """Test marking task as failed with retry."""
        task_id = queue.enqueue("test_task", {}, priority=1)
        queue.dequeue()

        queue.complete(task_id, success=False, error="Test error")

        task = queue.get_task(task_id)
        # Should be pending for retry
        assert task["status"] == "pending"
        assert task["retry_count"] == 1
        assert task["error_message"] == "Test error"

    def test_complete_failure_max_retries(self, queue):
        """Test marking task as failed after max retries."""
        task_id = queue.enqueue("test_task", {})

        # Exhaust retries
        for _ in range(4):
            queue.dequeue()
            queue.complete(task_id, success=False, error="Error")

        task = queue.get_task(task_id)
        assert task["status"] == "failed"
        assert task["retry_count"] == 3

    def test_get_stats_empty(self, queue):
        """Test stats on empty queue."""
        stats = queue.get_stats()
        assert stats == {
            "pending": 0,
            "processing": 0,
            "completed": 0,
            "failed": 0
        }

    def test_get_stats_with_tasks(self, queue):
        """Test stats with various task states."""
        # Create pending task - use delay so it stays pending
        pending_tid = queue.enqueue("test", {}, delay_seconds=3600)

        # Create processing task
        processing_tid = queue.enqueue("test", {})
        queue.dequeue()  # This will get the processing task (no delay)

        # Create completed task
        completed_tid = queue.enqueue("test", {})
        task = queue.dequeue()
        assert task is not None
        queue.complete(task["id"], success=True)

        # Create failed task - exhaust retries without delay
        # Insert directly with max_retries=0 to avoid retry delays
        import sqlite3
        conn = sqlite3.connect(queue.db_path)
        conn.execute("""
            INSERT INTO tasks (task_type, payload, status, max_retries, retry_count)
            VALUES (?, ?, ?, ?, ?)
        """, ("test", "{}", "pending", 0, 0))
        failed_tid = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        conn.commit()
        conn.close()

        # Dequeue and fail it immediately (no retries possible)
        task = queue.dequeue()
        assert task is not None
        queue.complete(task["id"], success=False)

        stats = queue.get_stats()
        assert stats["pending"] == 1  # The delayed task
        assert stats["processing"] == 1  # The processing task
        assert stats["completed"] == 1  # The completed task
        assert stats["failed"] == 1  # The failed task


class TestSQLiteQueuePriority:
    """Priority ordering tests for SQLiteQueue."""

    @pytest.fixture
    def temp_db(self):
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            db_path = f.name
        yield db_path
        if os.path.exists(db_path):
            os.unlink(db_path)

    @pytest.fixture
    def queue(self, temp_db):
        q = SQLiteQueue(db_path=temp_db)
        yield q
        q.close()

    def test_higher_priority_first(self, queue):
        """Test that higher priority tasks are dequeued first."""
        low_id = queue.enqueue("task", {"priority": "low"}, priority=1)
        high_id = queue.enqueue("task", {"priority": "high"}, priority=10)
        med_id = queue.enqueue("task", {"priority": "medium"}, priority=5)

        # Should get high priority first
        task1 = queue.dequeue()
        assert task1["payload"]["priority"] == "high"

        # Then medium
        task2 = queue.dequeue()
        assert task2["payload"]["priority"] == "medium"

        # Then low
        task3 = queue.dequeue()
        assert task3["payload"]["priority"] == "low"

    def test_fifo_same_priority(self, queue):
        """Test FIFO ordering for same priority tasks."""
        queue.enqueue("task", {"order": 1}, priority=5)
        queue.enqueue("task", {"order": 2}, priority=5)
        queue.enqueue("task", {"order": 3}, priority=5)

        task1 = queue.dequeue()
        task2 = queue.dequeue()
        task3 = queue.dequeue()

        assert task1["payload"]["order"] == 1
        assert task2["payload"]["order"] == 2
        assert task3["payload"]["order"] == 3


class TestSQLiteQueueDelay:
    """Delayed task tests for SQLiteQueue."""

    @pytest.fixture
    def temp_db(self):
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            db_path = f.name
        yield db_path
        if os.path.exists(db_path):
            os.unlink(db_path)

    @pytest.fixture
    def queue(self, temp_db):
        q = SQLiteQueue(db_path=temp_db)
        yield q
        q.close()

    def test_delayed_task_not_immediately_available(self, queue):
        """Test that delayed tasks are not immediately available."""
        queue.enqueue("task", {}, delay_seconds=3600)

        task = queue.dequeue()
        assert task is None

    def test_delayed_task_available_after_delay(self, queue):
        """Test that delayed tasks become available after delay."""
        task_id = queue.enqueue("task", {}, delay_seconds=1)

        # Should not be available immediately
        assert queue.dequeue() is None

        # Wait for delay
        time.sleep(1.5)

        # Should now be available
        task = queue.dequeue()
        assert task is not None
        assert task["id"] == task_id


class TestSQLiteQueueRetry:
    """Retry mechanism tests for SQLiteQueue."""

    @pytest.fixture
    def temp_db(self):
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            db_path = f.name
        yield db_path
        if os.path.exists(db_path):
            os.unlink(db_path)

    @pytest.fixture
    def queue(self, temp_db):
        q = SQLiteQueue(db_path=temp_db)
        yield q
        q.close()

    def test_retry_increments_count(self, queue):
        """Test that retry increments the retry count."""
        task_id = queue.enqueue("task", {})

        queue.dequeue()
        queue.complete(task_id, success=False)

        task = queue.get_task(task_id)
        assert task["retry_count"] == 1

    def test_retry_reschedules_with_backoff(self, queue):
        """Test that retry reschedules with exponential backoff."""
        task_id = queue.enqueue("task", {})

        queue.dequeue()
        queue.complete(task_id, success=False)

        task = queue.get_task(task_id)
        # Should be scheduled in the future (60 seconds from now for first retry)
        scheduled = task["scheduled_at"]
        created = task["created_at"]
        # Just verify it's different (delayed)
        assert scheduled != created

    def test_custom_max_retries(self, queue):
        """Test custom max retries setting."""
        # Create task with custom max_retries
        conn = sqlite3.connect(queue.db_path)
        conn.execute("""
            INSERT INTO tasks (task_type, payload, max_retries)
            VALUES (?, ?, ?)
        """, ("task", "{}", 5))
        task_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        conn.commit()
        conn.close()

        # Should allow up to 5 retries
        for i in range(5):
            queue.dequeue()
            queue.complete(task_id, success=False)
            task = queue.get_task(task_id)
            assert task["status"] == "pending"
            assert task["retry_count"] == i + 1

        # 6th failure should mark as failed
        queue.dequeue()
        queue.complete(task_id, success=False)
        task = queue.get_task(task_id)
        assert task["status"] == "failed"


class TestSQLiteQueueCleanup:
    """Cleanup functionality tests for SQLiteQueue."""

    @pytest.fixture
    def temp_db(self):
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            db_path = f.name
        yield db_path
        if os.path.exists(db_path):
            os.unlink(db_path)

    @pytest.fixture
    def queue(self, temp_db):
        q = SQLiteQueue(db_path=temp_db)
        yield q
        q.close()

    def test_cleanup_removes_old_completed(self, queue):
        """Test that cleanup removes old completed tasks."""
        # Manually insert old completed task
        conn = sqlite3.connect(queue.db_path)
        conn.execute("""
            INSERT INTO tasks (task_type, payload, status, created_at)
            VALUES (?, ?, ?, datetime(CURRENT_TIMESTAMP, '-10 days'))
        """, ("task", "{}", "completed"))
        conn.commit()
        conn.close()

        deleted = queue.cleanup(days=7)
        assert deleted == 1

        stats = queue.get_stats()
        assert stats["completed"] == 0

    def test_cleanup_keeps_recent_tasks(self, queue):
        """Test that cleanup keeps recent tasks."""
        task_id = queue.enqueue("task", {})
        queue.dequeue()
        queue.complete(task_id, success=True)

        deleted = queue.cleanup(days=7)
        assert deleted == 0

        stats = queue.get_stats()
        assert stats["completed"] == 1

    def test_cleanup_removes_old_failed(self, queue):
        """Test that cleanup removes old failed tasks."""
        # Manually insert old failed task
        conn = sqlite3.connect(queue.db_path)
        conn.execute("""
            INSERT INTO tasks (task_type, payload, status, created_at)
            VALUES (?, ?, ?, datetime(CURRENT_TIMESTAMP, '-10 days'))
        """, ("task", "{}", "failed"))
        conn.commit()
        conn.close()

        deleted = queue.cleanup(days=7)
        assert deleted == 1


class TestSQLiteQueueConcurrency:
    """Concurrent access tests for SQLiteQueue."""

    @pytest.fixture
    def temp_db(self):
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            db_path = f.name
        yield db_path
        if os.path.exists(db_path):
            os.unlink(db_path)

    def test_concurrent_enqueue(self, temp_db):
        """Test concurrent enqueue operations."""
        queue = SQLiteQueue(db_path=temp_db)

        def enqueue_tasks(n):
            for i in range(n):
                queue.enqueue("task", {"thread": n, "index": i})

        threads = []
        for i in range(5):
            t = threading.Thread(target=enqueue_tasks, args=(10,))
            threads.append(t)
            t.start()

        for t in threads:
            t.join()

        stats = queue.get_stats()
        assert stats["pending"] == 50
        queue.close()

    def test_concurrent_dequeue(self, temp_db):
        """Test concurrent dequeue operations."""
        queue = SQLiteQueue(db_path=temp_db)

        # Enqueue 100 tasks
        for i in range(100):
            queue.enqueue("task", {"index": i})

        results = []
        errors = []
        ready_event = threading.Event()
        completed_count = {'count': 0}
        lock = threading.Lock()

        def dequeue_tasks():
            try:
                # Wait for all threads to be ready
                ready_event.wait()

                while True:
                    task = queue.dequeue()
                    if task is None:
                        break
                    with lock:
                        results.append(task)
                        completed_count['count'] += 1
                    queue.complete(task["id"], success=True)
            except Exception as e:
                errors.append(str(e))

        threads = []
        for i in range(5):
            t = threading.Thread(target=dequeue_tasks)
            threads.append(t)
            t.start()

        # Signal all threads to start processing simultaneously
        ready_event.set()

        for t in threads:
            t.join()

        assert len(errors) == 0, f"Errors occurred: {errors}"
        assert len(results) == 100

        # Verify no duplicate tasks
        task_ids = [t["id"] for t in results]
        assert len(task_ids) == len(set(task_ids))

        stats = queue.get_stats()
        assert stats["completed"] == 100
        queue.close()

    def test_no_double_processing(self, temp_db):
        """Test that a task is never processed by two workers simultaneously."""
        queue = SQLiteQueue(db_path=temp_db)

        # Enqueue single task
        queue.enqueue("task", {"data": "important"})

        results = []

        def try_dequeue():
            task = queue.dequeue()
            if task:
                results.append(task)

        threads = []
        for i in range(10):
            t = threading.Thread(target=try_dequeue)
            threads.append(t)
            t.start()

        for t in threads:
            t.join()

        # Only one thread should have gotten the task
        assert len(results) == 1
        queue.close()

    def test_thread_pool_executor(self, temp_db):
        """Test queue with ThreadPoolExecutor."""
        queue = SQLiteQueue(db_path=temp_db)

        # Enqueue tasks
        for i in range(50):
            queue.enqueue("task", {"index": i})

        processed = []

        def process_task(i):
            task = queue.dequeue()
            if task:
                time.sleep(0.01)  # Simulate work
                queue.complete(task["id"], success=True)
                return task["id"]
            return None

        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(process_task, i) for i in range(60)]
            for future in as_completed(futures):
                result = future.result()
                if result:
                    processed.append(result)

        assert len(processed) == 50

        stats = queue.get_stats()
        assert stats["completed"] == 50
        queue.close()


class TestSQLiteQueueRequeue:
    """Tests for requeueing stuck processing tasks."""

    @pytest.fixture
    def temp_db(self):
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            db_path = f.name
        yield db_path
        if os.path.exists(db_path):
            os.unlink(db_path)

    @pytest.fixture
    def queue(self, temp_db):
        q = SQLiteQueue(db_path=temp_db)
        yield q
        q.close()

    def test_requeue_stuck_tasks(self, queue):
        """Test requeueing tasks stuck in processing."""
        # Manually insert old processing task
        conn = sqlite3.connect(queue.db_path)
        conn.execute("""
            INSERT INTO tasks (task_type, payload, status, processed_at)
            VALUES (?, ?, ?, datetime(CURRENT_TIMESTAMP, '-60 minutes'))
        """, ("task", "{}", "processing"))
        conn.commit()
        conn.close()

        requeued = queue.requeue_processing_tasks(timeout_minutes=30)
        assert requeued == 1

        stats = queue.get_stats()
        assert stats["pending"] == 1
        assert stats["processing"] == 0

    def test_no_requeue_recent_processing(self, queue):
        """Test that recent processing tasks are not requeued."""
        task_id = queue.enqueue("task", {})
        queue.dequeue()  # Marks as processing

        requeued = queue.requeue_processing_tasks(timeout_minutes=30)
        assert requeued == 0

        stats = queue.get_stats()
        assert stats["processing"] == 1


class TestSQLiteQueueEdgeCases:
    """Edge case tests for SQLiteQueue."""

    @pytest.fixture
    def temp_db(self):
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            db_path = f.name
        yield db_path
        if os.path.exists(db_path):
            os.unlink(db_path)

    @pytest.fixture
    def queue(self, temp_db):
        q = SQLiteQueue(db_path=temp_db)
        yield q
        q.close()

    def test_get_nonexistent_task(self, queue):
        """Test getting a task that doesn't exist."""
        task = queue.get_task(99999)
        assert task is None

    def test_complete_nonexistent_task(self, queue):
        """Test completing a task that doesn't exist returns False."""
        result = queue.complete(99999, success=True)
        assert result is False

    def test_empty_payload(self, queue):
        """Test task with empty payload."""
        task_id = queue.enqueue("task", {})
        task = queue.get_task(task_id)
        assert task["payload"] == {}

    def test_complex_payload(self, queue):
        """Test task with complex nested payload."""
        payload = {
            "string": "value",
            "number": 42,
            "boolean": True,
            "null": None,
            "list": [1, 2, 3],
            "nested": {"a": 1, "b": 2},
            "unicode": "中文测试"
        }
        task_id = queue.enqueue("task", payload)
        task = queue.get_task(task_id)
        assert task["payload"] == payload

    def test_negative_priority(self, queue):
        """Test task with negative priority."""
        task_id = queue.enqueue("task", {}, priority=-5)
        task = queue.get_task(task_id)
        assert task["priority"] == -5

    def test_large_priority_numbers(self, queue):
        """Test task with very large priority numbers."""
        task_id = queue.enqueue("task", {}, priority=999999)
        task = queue.get_task(task_id)
        assert task["priority"] == 999999

    def test_multiple_queues_same_db(self, temp_db):
        """Test that multiple queue instances can share the same database."""
        queue1 = SQLiteQueue(db_path=temp_db)
        queue2 = SQLiteQueue(db_path=temp_db)

        task_id = queue1.enqueue("task", {"from": "queue1"})
        task = queue2.get_task(task_id)

        assert task is not None
        assert task["payload"]["from"] == "queue1"

        queue1.close()
        queue2.close()
