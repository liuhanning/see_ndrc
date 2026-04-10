"""数据模型定义"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class Policy(BaseModel):
    """政策数据模型"""

    # 基本信息
    title: str = Field(..., description="政策标题")
    source: str = Field(..., description="发布机构/来源")
    publish_date: Optional[str] = Field(None, description="发布日期")
    doc_number: Optional[str] = Field(None, description="文号")
    url: str = Field(..., description="政策链接")

    # 内容
    summary: Optional[str] = Field(None, description="摘要/简介")
    content: Optional[str] = Field(None, description="全文内容")
    attachments: list[dict] = Field(default_factory=list, description="附件列表")

    # 分类
    category: Optional[str] = Field(None, description="分类：交通/低空经济")
    tags: list[str] = Field(default_factory=list, description="标签列表")

    # 元数据
    crawl_time: datetime = Field(default_factory=datetime.now, description="抓取时间")
    site: str = Field(..., description="来源网站")
    level: str = Field(default="local", description="级别：national/provincial/city")

    # 大模型分析字段 - 通用模式
    key_points: list[str] = Field(default_factory=list, description="要点列表")
    field_tag: Optional[str] = Field(None, description="领域标签")
    type_tag: Optional[str] = Field(None, description="文章性质标签")
    region_tag: Optional[str] = Field(None, description="地域标签")
    trend_judgment: Optional[str] = Field(None, description="趋势研判")
    value_score: Optional[int] = Field(None, description="价值评分 1-5")
    value_reason: Optional[str] = Field(None, description="评分理由")
    is_analyzed: bool = Field(default=False, description="是否已分析")
    analysis_mode: Optional[str] = Field(None, description="分析模式：general/consulting/investment/compliance")

    # 大模型分析字段 - 发改委咨询专用模式
    policy_level: Optional[str] = Field(None, description="政策层级：国发/发改/部委/地方")
    binding_force: Optional[str] = Field(None, description="约束力：强制性/指导性/鼓励性")
    implementation_form: Optional[str] = Field(None, description="落地形式：试点/全面/分阶段")
    core_measures: list[dict] = Field(default_factory=list, description="核心措施列表")
    implementation_difficulty: Optional[str] = Field(None, description="落地难度：高/中/低")
    regional_variation: Optional[str] = Field(None, description="地区差异分析")
    compliance_risks: list[str] = Field(default_factory=list, description="合规风险点")
    investment_opportunities: list[str] = Field(default_factory=list, description="投资机会")
    affected_sectors: list[str] = Field(default_factory=list, description="影响行业")
    superior_policies: list[str] = Field(default_factory=list, description="上位政策")
    supporting_measures: list[str] = Field(default_factory=list, description="配套措施预期")
    immediate_actions: list[str] = Field(default_factory=list, description="立即行动建议")
    monitoring_points: list[str] = Field(default_factory=list, description="跟踪节点")

    # === 新增：第三层决策支持维度 ===
    
    # 影响评估
    impact_scope: Optional[str] = Field(None, description="影响范围：全国/区域/行业/企业")
    impact_duration: Optional[str] = Field(None, description="影响周期：短期 (<1 年)/中期 (1-3 年)/长期 (>3 年)")
    affected_enterprises: list[str] = Field(default_factory=list, description="受影响企业类型列表")
    
    # 机会识别
    market_size: Optional[str] = Field(None, description="预期市场规模")
    investment_priority: Optional[str] = Field(None, description="投资优先级：高/中/低")
    policy_window: Optional[str] = Field(None, description="政策窗口期描述")
    
    # 风险预警
    compliance_deadline: Optional[str] = Field(None, description="合规截止时间")
    penalty_measures: list[str] = Field(default_factory=list, description="处罚措施列表")
    risk_level: Optional[str] = Field(None, description="风险等级：高/中/低")
    
    # 关联分析
    related_policies: list[dict] = Field(default_factory=list, description="关联政策 [{'policy_id': int, 'relation': str}, ...]")
    policy_chain: Optional[str] = Field(None, description="政策链条：上位政策→本政策→配套措施")
    
    # 执行跟踪
    milestone_dates: list[str] = Field(default_factory=list, description="关键节点日期列表")
    reporting_requirements: list[str] = Field(default_factory=list, description="报送要求列表")

    # 去重指纹
    @property
    def fingerprint(self) -> str:
        """生成去重指纹"""
        return f"{self.site}:{self.title}:{self.publish_date}"

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
