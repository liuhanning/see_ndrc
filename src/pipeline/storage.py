"""数据库存储模块"""
import sqlite3
from pathlib import Path
from typing import List, Optional
from datetime import datetime

from ..utils.config import config
from ..utils.logger import logger
from .models import Policy
import json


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
                    attachments TEXT,
                    -- 通用分析字段
                    key_points TEXT,
                    field_tag TEXT,
                    type_tag TEXT,
                    region_tag TEXT,
                    trend_judgment TEXT,
                    value_score INTEGER,
                    value_reason TEXT,
                    is_analyzed INTEGER DEFAULT 0,
                    analysis_mode TEXT,
                    -- 发改委咨询专用字段
                    policy_level TEXT,
                    binding_force TEXT,
                    implementation_form TEXT,
                    core_measures TEXT,
                    implementation_difficulty TEXT,
                    regional_variation TEXT,
                    compliance_risks TEXT,
                    investment_opportunities TEXT,
                    affected_sectors TEXT,
                    superior_policies TEXT,
                    supporting_measures TEXT,
                    immediate_actions TEXT,
                    monitoring_points TEXT,
                    -- 第三层决策支持维度
                    impact_scope TEXT,
                    impact_duration TEXT,
                    affected_enterprises TEXT,
                    market_size TEXT,
                    investment_priority TEXT,
                    policy_window TEXT,
                    compliance_deadline TEXT,
                    penalty_measures TEXT,
                    risk_level TEXT,
                    related_policies TEXT,
                    policy_chain TEXT,
                    milestone_dates TEXT,
                    reporting_requirements TEXT
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_category ON policies(category)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_site ON policies(site)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_publish_date ON policies(publish_date)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_is_analyzed ON policies(is_analyzed)")
            conn.commit()
        logger.info(f"数据库初始化：{self.db_path}")

    def _json_dumps(self, data):
        """安全地序列化数据为 JSON"""
        if data is None:
            return '[]'
        return json.dumps(data)

    def save(self, policy: Policy) -> bool:
        """保存单条政策

        Args:
            policy: Policy 对象

        Returns:
            是否保存成功
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    INSERT OR REPLACE INTO policies
                    (title, source, publish_date, doc_number, url, summary, content,
                     category, tags, site, level, crawl_time, attachments,
                     key_points, field_tag, type_tag, region_tag, trend_judgment,
                     value_score, value_reason, is_analyzed, analysis_mode,
                     policy_level, binding_force, implementation_form, core_measures,
                     implementation_difficulty, regional_variation, compliance_risks,
                     investment_opportunities, affected_sectors, superior_policies,
                     supporting_measures, immediate_actions, monitoring_points,
                     impact_scope, impact_duration, affected_enterprises,
                     market_size, investment_priority, policy_window,
                     compliance_deadline, penalty_measures, risk_level,
                     related_policies, policy_chain, milestone_dates, reporting_requirements)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                    self._json_dumps(policy.attachments),
                    self._json_dumps(policy.key_points),
                    policy.field_tag,
                    policy.type_tag,
                    policy.region_tag,
                    policy.trend_judgment,
                    policy.value_score,
                    policy.value_reason,
                    1 if policy.is_analyzed else 0,
                    policy.analysis_mode,
                    policy.policy_level,
                    policy.binding_force,
                    policy.implementation_form,
                    self._json_dumps(policy.core_measures),
                    policy.implementation_difficulty,
                    policy.regional_variation,
                    self._json_dumps(policy.compliance_risks),
                    self._json_dumps(policy.investment_opportunities),
                    self._json_dumps(policy.affected_sectors),
                    self._json_dumps(policy.superior_policies),
                    self._json_dumps(policy.supporting_measures),
                    self._json_dumps(policy.immediate_actions),
                    self._json_dumps(policy.monitoring_points),
                    # 新增字段
                    policy.impact_scope,
                    policy.impact_duration,
                    self._json_dumps(policy.affected_enterprises),
                    policy.market_size,
                    policy.investment_priority,
                    policy.policy_window,
                    policy.compliance_deadline,
                    self._json_dumps(policy.penalty_measures),
                    policy.risk_level,
                    self._json_dumps(policy.related_policies),
                    policy.policy_chain,
                    self._json_dumps(policy.milestone_dates),
                    self._json_dumps(policy.reporting_requirements)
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
        saved = 0
        with sqlite3.connect(self.db_path) as conn:
            for policy in policies:
                try:
                    conn.execute("""
                        INSERT OR REPLACE INTO policies
                        (title, source, publish_date, doc_number, url, summary, content,
                         category, tags, site, level, crawl_time, attachments,
                         key_points, field_tag, type_tag, region_tag, trend_judgment,
                         value_score, value_reason, is_analyzed, analysis_mode,
                         policy_level, binding_force, implementation_form, core_measures,
                         implementation_difficulty, regional_variation, compliance_risks,
                         investment_opportunities, affected_sectors, superior_policies,
                         supporting_measures, immediate_actions, monitoring_points,
                         impact_scope, impact_duration, affected_enterprises,
                         market_size, investment_priority, policy_window,
                         compliance_deadline, penalty_measures, risk_level,
                         related_policies, policy_chain, milestone_dates, reporting_requirements)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                        self._json_dumps(policy.attachments),
                        self._json_dumps(policy.key_points),
                        policy.field_tag,
                        policy.type_tag,
                        policy.region_tag,
                        policy.trend_judgment,
                        policy.value_score,
                        policy.value_reason,
                        1 if policy.is_analyzed else 0,
                        policy.analysis_mode,
                        policy.policy_level,
                        policy.binding_force,
                        policy.implementation_form,
                        self._json_dumps(policy.core_measures),
                        policy.implementation_difficulty,
                        policy.regional_variation,
                        self._json_dumps(policy.compliance_risks),
                        self._json_dumps(policy.investment_opportunities),
                        self._json_dumps(policy.affected_sectors),
                        self._json_dumps(policy.superior_policies),
                        self._json_dumps(policy.supporting_measures),
                        self._json_dumps(policy.immediate_actions),
                        self._json_dumps(policy.monitoring_points),
                        # 新增字段
                        policy.impact_scope,
                        policy.impact_duration,
                        self._json_dumps(policy.affected_enterprises),
                        policy.market_size,
                        policy.investment_priority,
                        policy.policy_window,
                        policy.compliance_deadline,
                        self._json_dumps(policy.penalty_measures),
                        policy.risk_level,
                        self._json_dumps(policy.related_policies),
                        policy.policy_chain,
                        self._json_dumps(policy.milestone_dates),
                        self._json_dumps(policy.reporting_requirements)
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

    def add_new_columns(self):
        """为现有数据库添加新字段（迁移）"""
        new_columns = [
            ('impact_scope', 'TEXT'),
            ('impact_duration', 'TEXT'),
            ('affected_enterprises', 'TEXT'),
            ('market_size', 'TEXT'),
            ('investment_priority', 'TEXT'),
            ('policy_window', 'TEXT'),
            ('compliance_deadline', 'TEXT'),
            ('penalty_measures', 'TEXT'),
            ('risk_level', 'TEXT'),
            ('related_policies', 'TEXT'),
            ('policy_chain', 'TEXT'),
            ('milestone_dates', 'TEXT'),
            ('reporting_requirements', 'TEXT'),
        ]
        
        with sqlite3.connect(self.db_path) as conn:
            for col_name, col_type in new_columns:
                try:
                    conn.execute(f"ALTER TABLE policies ADD COLUMN {col_name} {col_type}")
                    logger.info(f"添加字段：{col_name}")
                except sqlite3.OperationalError as e:
                    if "duplicate column" in str(e).lower():
                        logger.debug(f"字段已存在：{col_name}")
                    else:
                        raise
            conn.commit()
        logger.info("数据库迁移完成")
