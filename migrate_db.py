#!/usr/bin/env python3
"""数据库迁移脚本 - 添加新的分析维度字段"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.pipeline.storage import PolicyDatabase
from src.utils.logger import logger

def main():
    logger.info("=" * 60)
    logger.info("数据库迁移：添加新的分析维度字段")
    logger.info("=" * 60)
    
    db = PolicyDatabase()
    db.add_new_columns()
    
    logger.info("迁移完成！")
    logger.info("")
    logger.info("新增字段列表：")
    logger.info("  影响评估：impact_scope, impact_duration, affected_enterprises")
    logger.info("  机会识别：market_size, investment_priority, policy_window")
    logger.info("  风险预警：compliance_deadline, penalty_measures, risk_level")
    logger.info("  关联分析：related_policies, policy_chain")
    logger.info("  执行跟踪：milestone_dates, reporting_requirements")

if __name__ == "__main__":
    main()
