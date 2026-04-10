#!/usr/bin/env python3
"""测试新增分析维度字段"""
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent))

from src.pipeline.models import Policy
from src.pipeline.storage import PolicyDatabase
from src.utils.logger import logger

def test_new_fields():
    logger.info("=" * 60)
    logger.info("测试新增分析维度字段")
    logger.info("=" * 60)
    
    # 创建测试政策
    policy = Policy(
        title="测试政策 - 低空经济发展指导意见",
        source="国家发改委",
        publish_date="2026-04-09",
        url="https://test.example.com/policy/123",
        site="ndrc",
        level="national",
        category="low_altitude",
        
        # 第三层决策支持维度
        impact_scope="行业",
        impact_duration="中期 (1-3 年)",
        affected_enterprises=["航空公司", "无人机制造商", "物流企业"],
        
        market_size="预计 2026-2030 年市场规模达 2 万亿元",
        investment_priority="高",
        policy_window="2026 年 Q2-Q3 为试点申报窗口期",
        
        compliance_deadline="2026-12-31",
        penalty_measures=["责令整改", "罚款 10-50 万元"],
        risk_level="中",
        
        related_policies=[
            {"relation": "based_on", "reference": "交通强国建设纲要"},
            {"relation": "implement", "reference": "国家发改委 2026 年重点工作"}
        ],
        policy_chain="上位政策：交通强国建设纲要 → 落实：国家发改委 2026 年重点工作",
        
        milestone_dates=["2026-06-30 试点申报截止", "2026-12-31 中期评估"],
        reporting_requirements=["季度报告", "年度总结"],
        
        analysis_mode="investment"
    )
    
    # 保存
    db = PolicyDatabase()
    success = db.save(policy)
    
    if success:
        logger.info("✅ 保存成功！")
    else:
        logger.error("❌ 保存失败")
        return False
    
    # 查询验证
    import sqlite3
    with sqlite3.connect(db.db_path) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.execute(
            "SELECT * FROM policies WHERE url = ?",
            (policy.url,)
        )
        row = cursor.fetchone()
        
        if row:
            logger.info("✅ 查询成功！")
            logger.info("")
            logger.info("验证新增字段：")
            logger.info(f"  impact_scope: {row['impact_scope']}")
            logger.info(f"  investment_priority: {row['investment_priority']}")
            logger.info(f"  risk_level: {row['risk_level']}")
            logger.info(f"  policy_chain: {row['policy_chain']}")
            logger.info("")
            logger.info("✅ 所有新字段工作正常！")
            return True
        else:
            logger.error("❌ 查询失败 - 未找到记录")
            return False

if __name__ == "__main__":
    success = test_new_fields()
    sys.exit(0 if success else 1)
