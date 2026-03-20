"""Storage management for topics data"""

import json
import csv
import sqlite3
from pathlib import Path
from datetime import datetime
from typing import List, Optional
from .models import HotTopic


class StorageManager:
    """存储管理器 - 处理多种输出格式

    支持:
    - JSON 文件输出
    - CSV 文件输出
    - SQLite 数据库存储
    """

    def __init__(self, db_path: str = "data/topics.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        """初始化数据库表结构"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS topics (
                    id TEXT PRIMARY KEY,
                    platform TEXT NOT NULL,
                    rank INTEGER,
                    title TEXT NOT NULL,
                    hot_value TEXT,
                    url TEXT,
                    category TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    extra TEXT
                )
            """)
            # 创建索引
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_platform_time
                ON topics(platform, created_at)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_created_at
                ON topics(created_at)
            """)
            conn.commit()

    def save_to_json(self, topics: List[HotTopic], filepath: str) -> bool:
        """保存话题列表到 JSON 文件"""
        try:
            data = {
                "fetch_time": datetime.now().isoformat(),
                "count": len(topics),
                "topics": [t.to_dict() for t in topics]
            }
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            return True
        except (IOError, TypeError) as e:
            print(f"Error saving to JSON: {e}")
            return False

    def save_to_csv(self, topics: List[HotTopic], filepath: str) -> bool:
        """保存话题列表到 CSV 文件"""
        try:
            with open(filepath, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['rank', 'title', 'hot_value', 'url', 'platform', 'category'])
                for topic in topics:
                    writer.writerow([
                        topic.rank,
                        topic.title,
                        topic.hot_value or '',
                        topic.url or '',
                        topic.platform,
                        topic.category or ''
                    ])
            return True
        except IOError as e:
            print(f"Error saving to CSV: {e}")
            return False

    def save_to_db(self, topics: List[HotTopic]) -> int:
        """保存话题列表到数据库，返回插入数量"""
        if not topics:
            return 0

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            inserted = 0
            for topic in topics:
                try:
                    cursor.execute("""
                        INSERT INTO topics
                        (id, platform, rank, title, hot_value, url, category, created_at, extra)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, topic.to_db_tuple())
                    inserted += 1
                except sqlite3.IntegrityError:
                    # 重复ID，跳过
                    pass
            conn.commit()
            return inserted

    def query_recent(self, platform: Optional[str] = None, limit: int = 50) -> List[HotTopic]:
        """查询最近的话题"""
        with sqlite3.connect(self.db_path) as conn:
            if platform:
                cursor = conn.execute(
                    """SELECT * FROM topics WHERE platform = ?
                       ORDER BY created_at DESC LIMIT ?""",
                    (platform, limit)
                )
            else:
                cursor = conn.execute(
                    """SELECT * FROM topics ORDER BY created_at DESC LIMIT ?""",
                    (limit,)
                )
            rows = cursor.fetchall()
            return [HotTopic.from_db_row(row) for row in rows]

    def query_history(self, platform: str, title: str, hours: int = 24) -> List[HotTopic]:
        """查询特定话题的历史记录"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                """SELECT * FROM topics
                   WHERE platform = ? AND title = ?
                   AND created_at > datetime('now', '-{} hours')
                   ORDER BY created_at DESC""".format(hours),
                (platform, title)
            )
            rows = cursor.fetchall()
            return [HotTopic.from_db_row(row) for row in rows]
