"""SQLite-based local file queue for async task processing.

This module provides a reliable, concurrent task queue using SQLite as the
backend storage. It supports priorities, delayed tasks, and retry mechanisms.
"""

import json
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Generator, List, Optional


# Adapter for datetime objects to handle timezone-aware datetimes in SQLite
def _adapt_datetime(dt: datetime) -> str:
    """Convert datetime to ISO format string for SQLite storage."""
    return dt.isoformat()


def _convert_datetime(s: bytes) -> datetime:
    """Convert ISO format string from SQLite to datetime."""
    return datetime.fromisoformat(s.decode())


# Register adapters for datetime handling
sqlite3.register_adapter(datetime, _adapt_datetime)
sqlite3.register_converter("TIMESTAMP", _convert_datetime)


class SQLiteQueue:
    """A SQLite-based task queue with priority, delay, and retry support.

    This queue is designed for local file-based async task processing in
    the Topic Hub web service. It supports concurrent access through
    SQLite's transaction mechanisms.

    Attributes:
        db_path: Path to the SQLite database file.
    """

    def __init__(self, db_path: str = "data/queue/task_queue.db"):
        """Initialize the queue with the given database path.

        Args:
            db_path: Path to the SQLite database file.
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        # Thread-local storage for connections
        self._local = threading.local()
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        """Get a thread-local database connection.

        Returns:
            A SQLite connection object unique to the current thread.
        """
        if not hasattr(self._local, 'connection') or self._local.connection is None:
            self._local.connection = sqlite3.connect(
                str(self.db_path),
                timeout=30.0,
                check_same_thread=False,
                detect_types=sqlite3.PARSE_DECLTYPES
            )
            self._local.connection.row_factory = sqlite3.Row
            # Enable WAL mode for better concurrency
            self._local.connection.execute("PRAGMA journal_mode=WAL")
            self._local.connection.execute("PRAGMA synchronous=NORMAL")
        return self._local.connection

    @contextmanager
    def _get_conn(self) -> Generator[sqlite3.Connection, None, None]:
        """Context manager for database connections.

        Yields:
            A SQLite connection object with row factory configured.
        """
        conn = self._get_connection()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    def _init_db(self) -> None:
        """Initialize the database schema."""
        with self._get_conn() as conn:
            # Create tasks table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_type VARCHAR(50) NOT NULL,
                    payload JSON NOT NULL,
                    status VARCHAR(20) DEFAULT 'pending',
                    priority INTEGER DEFAULT 0,
                    retry_count INTEGER DEFAULT 0,
                    max_retries INTEGER DEFAULT 3,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    scheduled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    processed_at TIMESTAMP,
                    error_message TEXT
                )
            """)

            # Create indexes for efficient querying
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_tasks_status_scheduled
                ON tasks(status, scheduled_at)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_tasks_type
                ON tasks(task_type)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_tasks_priority_created
                ON tasks(priority DESC, created_at ASC)
            """)

    def enqueue(
        self,
        task_type: str,
        payload: Dict[str, Any],
        priority: int = 0,
        delay_seconds: int = 0
    ) -> int:
        """Add a task to the queue.

        Args:
            task_type: Type of the task (e.g., 'fetch_platform', 'cleanup').
            payload: Task parameters as a dictionary.
            priority: Priority level (higher numbers = higher priority).
            delay_seconds: Delay before the task becomes available.

        Returns:
            The ID of the newly created task.
        """
        scheduled_at = datetime.now(timezone.utc)
        if delay_seconds > 0:
            scheduled_at += timedelta(seconds=delay_seconds)

        with self._get_conn() as conn:
            cursor = conn.execute(
                """
                INSERT INTO tasks (task_type, payload, priority, scheduled_at)
                VALUES (?, ?, ?, ?)
                """,
                (task_type, json.dumps(payload, ensure_ascii=False), priority, scheduled_at)
            )
            return cursor.lastrowid

    def dequeue(self, task_types: Optional[List[str]] = None) -> Optional[Dict[str, Any]]:
        """Retrieve and lock the next available task.

        This method atomically selects the highest priority pending task
        that is ready for execution and marks it as 'processing'.

        Args:
            task_types: Optional list of task types to filter by.

        Returns:
            A dictionary containing task details, or None if no task is available.
        """
        conn = self._get_connection()

        # Use BEGIN IMMEDIATE to acquire exclusive lock immediately
        conn.execute("BEGIN IMMEDIATE")

        try:
            # Build query based on task type filter
            if task_types:
                placeholders = ",".join("?" * len(task_types))
                type_filter = f"AND task_type IN ({placeholders})"
                # scheduled_at comes first in the query, then task_types
                params = (datetime.now(timezone.utc), *task_types)
            else:
                type_filter = ""
                params = (datetime.now(timezone.utc),)

            # Find the highest priority pending task that is ready
            cursor = conn.execute(
                f"""
                SELECT * FROM tasks
                WHERE status = 'pending'
                AND scheduled_at <= ?
                {type_filter}
                ORDER BY priority DESC, created_at ASC
                LIMIT 1
                """,
                params
            )
            row = cursor.fetchone()

            if not row:
                conn.execute("COMMIT")
                return None

            # Mark as processing
            conn.execute(
                """
                UPDATE tasks
                SET status = 'processing', processed_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (row["id"],)
            )
            conn.execute("COMMIT")

            # Build return data after transaction is committed
            # This ensures transaction integrity - all DB operations complete first
            task_data = {
                "id": row["id"],
                "task_type": row["task_type"],
                "payload": json.loads(row["payload"]),
                "priority": row["priority"],
                "retry_count": row["retry_count"],
                "max_retries": row["max_retries"],
                "created_at": row["created_at"],
                "scheduled_at": row["scheduled_at"]
            }
            return task_data
        except Exception:
            conn.execute("ROLLBACK")
            raise

    def complete(
        self,
        task_id: int,
        success: bool = True,
        error: Optional[str] = None
    ) -> bool:
        """Mark a task as completed or failed.

        If the task failed and hasn't exceeded max retries, it will be
        rescheduled with an exponential backoff.

        Args:
            task_id: The ID of the task to complete.
            success: Whether the task completed successfully.
            error: Error message if the task failed.

        Returns:
            True if the task was found and updated, False if the task does not exist.
        """
        with self._get_conn() as conn:
            # First check if task exists
            row = conn.execute(
                "SELECT retry_count, max_retries FROM tasks WHERE id = ?",
                (task_id,)
            ).fetchone()

            if not row:
                return False

            if success:
                conn.execute(
                    """
                    UPDATE tasks
                    SET status = 'completed', error_message = NULL
                    WHERE id = ?
                    """,
                    (task_id,)
                )
            else:
                if row["retry_count"] < row["max_retries"]:
                    # Calculate exponential backoff: 60s, 120s, 240s...
                    retry_delay = 60 * (2 ** row["retry_count"])
                    conn.execute(
                        """
                        UPDATE tasks
                        SET status = 'pending',
                            retry_count = retry_count + 1,
                            scheduled_at = datetime(CURRENT_TIMESTAMP, ?),
                            error_message = ?
                        WHERE id = ?
                        """,
                        (f"+{retry_delay} seconds", error, task_id)
                    )
                else:
                    # Mark as permanently failed
                    conn.execute(
                        """
                        UPDATE tasks
                        SET status = 'failed', error_message = ?
                        WHERE id = ?
                        """,
                        (error, task_id)
                    )
            return True

    def get_stats(self) -> Dict[str, int]:
        """Get queue statistics by status.

        Returns:
            A dictionary with counts for each task status.
        """
        with self._get_conn() as conn:
            cursor = conn.execute(
                """
                SELECT status, COUNT(*) as count
                FROM tasks
                GROUP BY status
                """
            )
            stats = {row["status"]: row["count"] for row in cursor.fetchall()}
            return {
                "pending": stats.get("pending", 0),
                "processing": stats.get("processing", 0),
                "completed": stats.get("completed", 0),
                "failed": stats.get("failed", 0)
            }

    def cleanup(self, days: int = 7) -> int:
        """Remove old completed and failed tasks.

        Args:
            days: Remove tasks older than this many days.

        Returns:
            The number of tasks removed.
        """
        with self._get_conn() as conn:
            cursor = conn.execute(
                """
                DELETE FROM tasks
                WHERE status IN ('completed', 'failed')
                AND created_at < datetime(CURRENT_TIMESTAMP, ?)
                """,
                (f"-{days} days",)
            )
            return cursor.rowcount

    def get_task(self, task_id: int) -> Optional[Dict[str, Any]]:
        """Get a specific task by ID.

        Args:
            task_id: The ID of the task to retrieve.

        Returns:
            Task details as a dictionary, or None if not found.
        """
        with self._get_conn() as conn:
            cursor = conn.execute(
                "SELECT * FROM tasks WHERE id = ?",
                (task_id,)
            )
            row = cursor.fetchone()

            if not row:
                return None

            return {
                "id": row["id"],
                "task_type": row["task_type"],
                "payload": json.loads(row["payload"]),
                "status": row["status"],
                "priority": row["priority"],
                "retry_count": row["retry_count"],
                "max_retries": row["max_retries"],
                "created_at": row["created_at"],
                "scheduled_at": row["scheduled_at"],
                "processed_at": row["processed_at"],
                "error_message": row["error_message"]
            }

    def requeue_processing_tasks(self, timeout_minutes: int = 30) -> int:
        """Requeue tasks stuck in processing state.

        This is useful for recovering from crashes where tasks were left
        in the 'processing' state.

        Args:
            timeout_minutes: Consider tasks stuck if processing longer than this.

        Returns:
            Number of tasks requeued.
        """
        with self._get_conn() as conn:
            cursor = conn.execute(
                """
                UPDATE tasks
                SET status = 'pending',
                    processed_at = NULL
                WHERE status = 'processing'
                AND processed_at < datetime(CURRENT_TIMESTAMP, ?)
                """,
                (f"-{timeout_minutes} minutes",)
            )
            return cursor.rowcount

    def close(self) -> None:
        """Close the database connection for the current thread."""
        if hasattr(self._local, 'connection') and self._local.connection:
            self._local.connection.close()
            self._local.connection = None
