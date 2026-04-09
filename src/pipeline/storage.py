"""数据库存储模块"""
import sqlite3
from pathlib import Path
from typing import List, Optional
from datetime import datetime

from ..utils.config import config
from ..utils.logger import logger
from .models import Policy


class PolicyDatabase:
    """政策数据库"""

    def __init__(self):
        db_config = config.database_config
        self.db_path = Path(db_config.get("sqlite_path", "data/policies.db"))
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        """初始化数据库"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS policies (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    source TEXT NOT NULL,
                    publish_date TEXT,
                    doc_number TEXT,
                    url TEXT NOT NULL UNIQUE,
                    summary TEXT,
                    content TEXT,
                    category TEXT,
                    tags TEXT,
                    site TEXT NOT NULL,
                    level TEXT NOT NULL,
                    crawl_time TEXT NOT NULL,
                    attachments TEXT
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_category ON policies(category)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_site ON policies(site)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_publish_date ON policies(publish_date)")
            conn.commit()
        logger.info(f"数据库初始化：{self.db_path}")

    def save(self, policy: Policy) -> bool:
        """保存单条政策

        Args:
            policy: Policy 对象

        Returns:
            是否保存成功
        """
        try:
            import json
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    INSERT OR REPLACE INTO policies
                    (title, source, publish_date, doc_number, url, summary, content,
                     category, tags, site, level, crawl_time, attachments)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    policy.title,
                    policy.source,
                    policy.publish_date,
                    policy.doc_number,
                    policy.url,
                    policy.summary,
                    policy.content,
                    policy.category,
                    ",".join(policy.tags) if policy.tags else None,
                    policy.site,
                    policy.level,
                    policy.crawl_time.isoformat(),
                    json.dumps(policy.attachments) if policy.attachments else None
                ))
                conn.commit()
            return True
        except Exception as e:
            logger.error(f"保存政策失败：{e}")
            return False

    def save_batch(self, policies: List[Policy]) -> int:
        """批量保存政策

        Args:
            policies: Policy 对象列表

        Returns:
            保存成功的数量
        """
        import json
        saved = 0
        with sqlite3.connect(self.db_path) as conn:
            for policy in policies:
                try:
                    conn.execute("""
                        INSERT OR REPLACE INTO policies
                        (title, source, publish_date, doc_number, url, summary, content,
                         category, tags, site, level, crawl_time, attachments)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        policy.title,
                        policy.source,
                        policy.publish_date,
                        policy.doc_number,
                        policy.url,
                        policy.summary,
                        policy.content,
                        policy.category,
                        ",".join(policy.tags) if policy.tags else None,
                        policy.site,
                        policy.level,
                        policy.crawl_time.isoformat(),
                        json.dumps(policy.attachments) if policy.attachments else None
                    ))
                    saved += 1
                except Exception as e:
                    logger.error(f"保存政策失败 {policy.url}: {e}")
            conn.commit()
        logger.info(f"批量保存完成：{saved}/{len(policies)} 条")
        return saved

    def get_latest_crawl_time(self, site: str) -> Optional[datetime]:
        """获取指定站点最后抓取时间

        Args:
            site: 站点名称

        Returns:
            最后抓取时间
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                "SELECT MAX(crawl_time) FROM policies WHERE site = ?", (site,)
            )
            row = cursor.fetchone()
            if row and row[0]:
                return datetime.fromisoformat(row[0])
        return None

    def get_policies_by_date(self, date: str) -> List[dict]:
        """按日期获取政策

        Args:
            date: 日期字符串 YYYY-MM-DD

        Returns:
            政策字典列表
        """
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(
                """SELECT * FROM policies
                   WHERE DATE(crawl_time) = ?
                   ORDER BY level DESC, crawl_time DESC""",
                (date,)
            )
            return [dict(row) for row in cursor.fetchall()]

    def get_recent_policies(self, days: int = 1) -> List[Policy]:
        """获取最近 N 天的政策

        Args:
            days: 天数

        Returns:
            Policy 对象列表
        """
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT * FROM policies
                WHERE DATE(crawl_time) >= DATE('now', ?)
                ORDER BY level DESC, crawl_time DESC
            """, (f"-{days} days",))

            policies = []
            for row in cursor.fetchall():
                policy = Policy(
                    title=row["title"],
                    source=row["source"],
                    publish_date=row["publish_date"],
                    doc_number=row["doc_number"],
                    url=row["url"],
                    summary=row["summary"],
                    content=row["content"],
                    category=row["category"],
                    tags=row["tags"].split(",") if row["tags"] else [],
                    site=row["site"],
                    level=row["level"],
                    crawl_time=datetime.fromisoformat(row["crawl_time"])
                )
                policies.append(policy)
            return policies
