#!/usr/bin/env python3
"""测试四种分析模式"""
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent))

from src.pipeline.models import Policy
from src.pipeline.analyzer import PolicyAnalyzer
from src.utils.logger import logger

def create_test_policy():
    """创建测试政策"""
    return Policy(
        title="关于推动低空经济高质量发展的指导意见",
        source="国家发改委",
        publish_date="2026-04-09",
        doc_number="发改基础〔2026〕123 号",
        url="https://test.example.com/policy/low-altitude-2026",
        site="ndrc",
        level="national",
        category="low_altitude",
        content="""
        为贯彻落实党中央、国务院关于发展低空经济的决策部署，现提出以下指导意见：
        
        一、总体要求
        到 2030 年，低空经济市场规模达到 2 万亿元，建成 1000 个以上通用机场。
        
        二、重点任务
        （一）完善基础设施。加快通用机场建设，完善空域管理体制。
        （二）培育市场主体。支持航空公司、无人机企业发展。
        （三）强化安全监管。建立低空飞行监管平台。
        
        三、保障措施
        （一）加强组织领导。各地要制定实施方案。
        （二）加大财政支持。设立低空经济发展专项资金。
        （三）严格监督检查。对违规行为依法处罚。
        
        本意见自 2026 年 5 月 1 日起施行，有效期至 2030 年 12 月 31 日。
        """
    )

def test_modes():
    logger.info("=" * 60)
    logger.info("测试四种分析模式")
    logger.info("=" * 60)
    
    analyzer = PolicyAnalyzer()
    
    modes = ["general", "consulting", "investment", "compliance"]
    
    for mode in modes:
        logger.info(f"\n{'='*40}")
        logger.info(f"测试【{mode}】模式")
        logger.info(f"{'='*40}")
        
        policy = create_test_policy()
        
        # 分析
        result = analyzer.analyze_policy(policy, mode=mode)
        
        if result.is_analyzed:
            logger.info(f"✅ {mode} 模式分析成功！")
            logger.info(f"   analysis_mode: {result.analysis_mode}")
            logger.info(f"   field_tag: {result.field_tag}")
            logger.info(f"   value_score: {result.value_score}")
            
            # 检查特有字段
            if mode == "investment":
                logger.info(f"   market_size: {result.market_size}")
                logger.info(f"   investment_priority: {result.investment_priority}")
                logger.info(f"   policy_window: {result.policy_window}")
            elif mode == "compliance":
                logger.info(f"   compliance_deadline: {result.compliance_deadline}")
                logger.info(f"   risk_level: {result.risk_level}")
                logger.info(f"   penalty_measures: {result.penalty_measures}")
            elif mode == "consulting":
                logger.info(f"   policy_level: {result.policy_level}")
                logger.info(f"   implementation_difficulty: {result.implementation_difficulty}")
        else:
            logger.error(f"❌ {mode} 模式分析失败")
    
    logger.info(f"\n{'='*60}")
    logger.info("测试完成！")
    logger.info(f"{'='*60}")

if __name__ == "__main__":
    test_modes()
