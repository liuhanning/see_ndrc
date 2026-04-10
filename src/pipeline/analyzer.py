"""
大模型分析模块 - 四模式版 for see_ndrc
支持：
1. 通用模式 (general) - 标准摘要视角
2. 咨询模式 (consulting) - 发改委咨询落地视角
3. 投资模式 (investment) - 投资机会导向
4. 合规模式 (compliance) - 合规风险导向

支持阿里百炼 (DashScope)/OpenAI/智谱 GLM
"""
import json
import requests
from typing import Optional, List
import logging

from ..utils.config import (
    LLM_PROVIDER,
    DASHSCOPE_API_KEY, DASHSCOPE_MODEL,
    OPENAI_API_KEY, OPENAI_BASE_URL, OPENAI_MODEL,
    ZHIPU_API_KEY, ZHIPU_MODEL
)
from .models import Policy
from .relation_extractor import extract_relations_from_policy

logger = logging.getLogger(__name__)

# 政府政策站点列表 - 默认使用咨询分析模式
CONSULTING_MODE_SITES = ["ndrc", "guizhou", "guizhou_drc", "mof", "miit", "mofcom"]


class PolicyAnalyzer:
    """政策大模型分析器 - 四模式"""

    def __init__(self):
        self.provider = LLM_PROVIDER
        # 默认标签
        self.field_tags = ["交通", "低空经济", "物流", "铁路", "公路", "航空", "智慧交通"]
        self.type_tags = ["政策文件", "规划方案", "指导意见", "通知公告", "评论观点"]
        # 分析模式配置
        self.mode = "auto"  # auto/investment/compliance/consulting/general
        self.auto_mode_sites = {
            "ndrc": "consulting",
            "guizhou": "consulting",
            "guizhou_drc": "consulting",
            "mof": "consulting",
            "miit": "consulting",
            "mofcom": "consulting",
        }

    def analyze_policy(self, policy: Policy, mode: str = None) -> Policy:
        """
        分析政策内容，支持多种分析模式

        Args:
            policy: Policy 对象
            mode: 分析模式 (auto/investment/compliance/consulting/general)

        Returns:
            分析后的 Policy 对象（已更新字段）
        """
        if not policy.content:
            logger.warning(f"政策内容为空，跳过分析：{policy.title}")
            return policy

        # 确定分析模式
        analysis_mode = mode or self.mode
        
        if analysis_mode == "auto":
            # 自动模式：根据站点选择
            if policy.site in self.auto_mode_sites:
                analysis_mode = self.auto_mode_sites.get(policy.site, "consulting")
            else:
                analysis_mode = "consulting"  # 默认用咨询模式
        
        logger.info(f"使用【{analysis_mode}模式】分析：{policy.title[:40]}... [site={policy.site}]")
        
        # 根据模式调用不同分析方法
        if analysis_mode == "investment":
            return self._analyze_investment_mode(policy)
        elif analysis_mode == "compliance":
            return self._analyze_compliance_mode(policy)
        elif analysis_mode == "consulting":
            return self._analyze_consulting_mode(policy)
        else:
            return self._analyze_general_mode(policy)

    def _analyze_general_mode(self, policy: Policy) -> Policy:
        """通用分析模式 - 适用于非政府政策来源"""
        content = self._truncate_content(policy.content)
        prompt = self._build_general_prompt(policy.title, content)

        try:
            result = self._call_llm(prompt)
            analysis = self._parse_general_result(result)

            policy.summary = analysis.get("summary", policy.summary)
            policy.key_points = analysis.get("key_points", [])
            policy.field_tag = analysis.get("field_tag")
            policy.type_tag = analysis.get("type_tag")
            policy.region_tag = analysis.get("region_tag")
            policy.trend_judgment = analysis.get("trend_judgment")
            policy.value_score = analysis.get("value_score")
            policy.value_reason = analysis.get("value_reason")
            policy.is_analyzed = True
            policy.analysis_mode = "general"

            logger.info(f"通用分析完成：{policy.title[:40]}... - 领域：{policy.field_tag}")
            return policy

        except Exception as e:
            logger.error(f"通用分析失败：{str(e)}")
            policy.is_analyzed = False
            return policy

    def _analyze_consulting_mode(self, policy: Policy) -> Policy:
        """咨询分析模式 - 适用于发改委等政府政策，强调落地视角"""
        content = self._truncate_content(policy.content, max_length=6000)
        prompt = self._build_consulting_prompt(
            title=policy.title,
            content=content,
            doc_number=policy.doc_number,
            source=policy.source,
            publish_date=policy.publish_date
        )

        try:
            result = self._call_llm(prompt)
            analysis = self._parse_consulting_result(result)

            # 通用字段
            policy.summary = analysis.get("summary", policy.summary)
            policy.key_points = analysis.get("key_points", [])
            policy.field_tag = analysis.get("field_tag")
            policy.type_tag = analysis.get("type_tag")
            policy.region_tag = analysis.get("region_tag")
            policy.trend_judgment = analysis.get("trend_judgment")
            policy.value_score = analysis.get("value_score")
            policy.value_reason = analysis.get("value_reason")

            # 咨询专用字段
            policy.policy_level = analysis.get("policy_level")
            policy.binding_force = analysis.get("binding_force")
            policy.implementation_form = analysis.get("implementation_form")
            policy.core_measures = analysis.get("core_measures", [])
            policy.implementation_difficulty = analysis.get("implementation_difficulty")
            policy.regional_variation = analysis.get("regional_variation")
            policy.compliance_risks = analysis.get("compliance_risks", [])
            policy.investment_opportunities = analysis.get("investment_opportunities", [])
            policy.affected_sectors = analysis.get("affected_sectors", [])
            policy.superior_policies = analysis.get("superior_policies", [])
            policy.supporting_measures = analysis.get("supporting_measures", [])
            policy.immediate_actions = analysis.get("immediate_actions", [])
            policy.monitoring_points = analysis.get("monitoring_points", [])

            policy.is_analyzed = True
            policy.analysis_mode = "consulting"

            logger.info(f"咨询分析完成：{policy.title[:40]}... - 层级：{policy.policy_level}, 落地难度：{policy.implementation_difficulty}")
            return policy

        except Exception as e:
            logger.error(f"咨询分析失败：{str(e)}")
            policy.is_analyzed = False
            return policy

    def _analyze_investment_mode(self, policy: Policy) -> Policy:
        """投资分析模式 - 侧重投资机会和市场影响"""
        content = self._truncate_content(policy.content, max_length=6000)
        prompt = self._build_investment_prompt(
            title=policy.title,
            content=content,
            source=policy.source
        )

        try:
            result = self._call_llm(prompt)
            analysis = self._parse_investment_result(result)

            # 通用字段
            policy.summary = analysis.get("summary", policy.summary)
            policy.key_points = analysis.get("key_points", [])
            policy.field_tag = analysis.get("field_tag")
            policy.value_score = analysis.get("value_score")
            policy.value_reason = analysis.get("value_reason")

            # 投资模式特有字段 - 机会识别
            policy.market_size = analysis.get("market_size")
            policy.investment_priority = analysis.get("investment_priority")
            policy.policy_window = analysis.get("policy_window")
            policy.investment_opportunities = analysis.get("investment_opportunities", [])
            policy.affected_sectors = analysis.get("affected_sectors", [])
            policy.affected_enterprises = analysis.get("affected_enterprises", [])

            # 影响评估
            policy.impact_scope = analysis.get("impact_scope")
            policy.impact_duration = analysis.get("impact_duration")

            # 关联分析（自动提取）
            relations = extract_relations_from_policy(policy)
            policy.related_policies = relations.get("related_policies", [])
            policy.policy_chain = relations.get("policy_chain", "")

            policy.is_analyzed = True
            policy.analysis_mode = "investment"

            logger.info(f"投资分析完成：{policy.title[:40]}... - 优先级：{policy.investment_priority}, 市场：{policy.market_size}")
            return policy

        except Exception as e:
            logger.error(f"投资分析失败：{str(e)}")
            policy.is_analyzed = False
            return policy

    def _analyze_compliance_mode(self, policy: Policy) -> Policy:
        """合规分析模式 - 侧重风险预警和合规要求"""
        content = self._truncate_content(policy.content, max_length=6000)
        prompt = self._build_compliance_prompt(
            title=policy.title,
            content=content,
            doc_number=policy.doc_number,
            source=policy.source
        )

        try:
            result = self._call_llm(prompt)
            analysis = self._parse_compliance_result(result)

            # 通用字段
            policy.summary = analysis.get("summary", policy.summary)
            policy.key_points = analysis.get("key_points", [])
            policy.field_tag = analysis.get("field_tag")
            policy.value_score = analysis.get("value_score")
            policy.value_reason = analysis.get("value_reason")

            # 合规模式特有字段 - 风险预警
            policy.compliance_deadline = analysis.get("compliance_deadline")
            policy.penalty_measures = analysis.get("penalty_measures", [])
            policy.risk_level = analysis.get("risk_level")
            policy.compliance_risks = analysis.get("compliance_risks", [])

            # 执行跟踪
            policy.milestone_dates = analysis.get("milestone_dates", [])
            policy.reporting_requirements = analysis.get("reporting_requirements", [])

            # 影响评估
            policy.impact_scope = analysis.get("impact_scope")
            policy.impact_duration = analysis.get("impact_duration")
            policy.affected_enterprises = analysis.get("affected_enterprises", [])

            policy.is_analyzed = True
            policy.analysis_mode = "compliance"

            logger.info(f"合规分析完成：{policy.title[:40]}... - 风险等级：{policy.risk_level}, 截止：{policy.compliance_deadline}")
            return policy

        except Exception as e:
            logger.error(f"合规分析失败：{str(e)}")
            policy.is_analyzed = False
            return policy

    def _truncate_content(self, content: str, max_length: int = 4000) -> str:
        """截断内容至指定长度"""
        if len(content) <= max_length:
            return content
        head_length = max_length // 2
        tail_length = max_length - head_length
        return content[:head_length] + "\n\n...（中间内容略）...\n\n" + content[-tail_length:]

    def _build_general_prompt(self, title: str, content: str) -> str:
        """构建通用分析 Prompt"""
        field_tags_str = ", ".join(self.field_tags)
        type_tags_str = ", ".join(self.type_tags)

        return f"""你是一位中国政府咨询领域的资深专家，擅长分析各类政策文件和行业资讯。

任务：对以下内容进行精准分析，提取核心信息。

标题：{title}

内容：
{content}

输出要求：必须以下面的 JSON 格式输出，不要有任何其他文字。

{{
  "summary": "摘要，150-200 字，结构化展现核心内容",
  "key_points": ["要点 1", "要点 2", "要点 3"],
  "field_tag": "领域标签（从下面选：{field_tags_str}）",
  "type_tag": "类型（从下面选：{type_tags_str}）",
  "region_tag": "地域范围",
  "trend_judgment": "趋势研判（50-100 字）",
  "value_score": 3,
  "value_reason": "评分理由"
}}

注意事项：
- 只输出 JSON，不要其他任何文字
- value_score: 1-5 分

JSON 输出："""

    def _build_consulting_prompt(self, title: str, content: str, doc_number: Optional[str],
                                  source: str, publish_date: Optional[str]) -> str:
        """构建发改委咨询分析 Prompt - 强调落地视角"""
        field_tags_str = ", ".join(self.field_tags)

        doc_info = f"\n文号：{doc_number}" if doc_number else ""
        date_info = f"\n发布日期：{publish_date}" if publish_date else ""

        return f"""你是一位服务于国家发改委政策研究室的资深咨询专家，专注于政策落地实施和咨询价值挖掘。

请从【咨询落地视角】分析以下政策文件，重点关注：
1. 政策层级定位和约束力
2. 核心措施条款及责任主体
3. 落地实施难度评估
4. 地区差异预期
5. 合规风险点
6. 投资机会识别
7. 配套措施完整性

政策要素：
- 标题：{title}
- 发文机关：{source}{doc_info}{date_info}

正文内容：
{content}

输出要求：必须以下面的 JSON 格式输出，不要有任何其他文字。

{{
  "summary": "政策摘要，200-300 字，突出核心措施和影响",
  "key_points": ["核心要点 1", "核心要点 2", "核心要点 3", "核心要点 4"],
  "field_tag": "领域标签（从下面选：{field_tags_str}）",
  "type_tag": "政策类型（国发/发改/部委/地方）",
  "region_tag": "地域范围（全国/具体省份）",
  "trend_judgment": "趋势研判（80-120 字，侧重实施影响）",
  "value_score": 4,
  "value_reason": "评分理由（侧重咨询价值）",

  "policy_level": "政策层级（国发/发改/部委/地方）",
  "binding_force": "约束力（强制性/指导性/鼓励性）",
  "implementation_form": "落地形式（试点先行/全面推进/分阶段实施）",
  "core_measures": [
    {{
      "clause": "核心措施条款",
      "responsible_party": "责任主体",
      "deadline": "时间节点",
      "funding_source": "资金来源"
    }}
  ],
  "implementation_difficulty": "落地难度评估（高/中/低）",
  "regional_variation": "地区差异分析（哪些地区压力大/有优势）",
  "compliance_risks": ["合规风险点 1", "合规风险点 2"],
  "investment_opportunities": ["投资机会 1", "投资机会 2"],
  "affected_sectors": ["受益行业", "承压行业"],
  "superior_policies": ["上位政策 1", "上位政策 2"],
  "supporting_measures": ["配套措施预期 1", "配套措施预期 2"],
  "immediate_actions": ["立即行动 1", "立即行动 2"],
  "monitoring_points": ["跟踪节点 1", "跟踪节点 2"]
}}

分析指引：
1. **policy_level 判断**：
   - "国发"：国务院发文（国发〔年份〕X 号）
   - "发改"：国家发改委发文（发改 XX 规/投/财〔年份〕X 号）
   - "部委"：其他部委发文
   - "地方"：省级及以下

2. **binding_force 判断**：
   - "强制性"：使用"应当""必须""不得"等强制性表述，有明确罚则
   - "指导性"：使用"鼓励""引导""支持"等表述，无强制罚则
   - "鼓励性"：纯引导性政策，无约束力

3. **implementation_difficulty 评估**：
   - "高"：涉及多部委协调、需立法配套、地方财政压力大
   - "中"：需地方细化方案、涉及部门配合
   - "低"：可直接执行、操作性强

注意事项：
- 只输出 JSON，不要其他任何文字
- core_measures 至少提取 1-3 条核心措施
- compliance_risks、investment_opportunities 等数组可为空
- value_score: 1-5 分，重大政策给 4-5 分

JSON 输出："""

    def _build_investment_prompt(self, title: str, content: str, source: str) -> str:
        """构建投资分析 Prompt - 侧重市场机会"""
        field_tags_str = ", ".join(self.field_tags)

        return f"""你是一位专注于基础设施和产业政策领域的投资分析师，擅长从政策中识别投资机会和市场趋势。

请从【投资机会视角】分析以下政策文件，重点关注：
1. 市场规模和增长预期
2. 投资优先级和窗口期
3. 受益行业和企业类型
4. 政策影响范围和周期

政策要素：
- 标题：{title}
- 发文机关：{source}

正文内容：
{content}

输出要求：必须以下面的 JSON 格式输出，不要有任何其他文字。

{{
  "summary": "投资摘要，200 字以内，突出市场机会",
  "key_points": ["投资要点 1", "投资要点 2", "投资要点 3"],
  "field_tag": "领域标签（从下面选：{field_tags_str}）",
  "value_score": 4,
  "value_reason": "评分理由（侧重投资价值）",

  "market_size": "预期市场规模（如：预计 2026-2030 年市场规模达 X 万亿元）",
  "investment_priority": "投资优先级（高/中/低）",
  "policy_window": "政策窗口期（如：2026 年 Q2-Q3 为试点申报窗口期）",
  "investment_opportunities": ["投资机会 1", "投资机会 2", "投资机会 3"],
  "affected_sectors": ["受益行业 1", "受益行业 2", "承压行业 1"],
  "affected_enterprises": ["受影响企业类型 1", "受影响企业类型 2"],
  "impact_scope": "影响范围（全国/区域/行业/企业）",
  "impact_duration": "影响周期（短期<1 年/中期 1-3 年/长期>3 年）"
}}

分析指引：
1. **market_size**：尽量量化，如"万亿级市场"、"百亿规模"
2. **investment_priority**：
   - "高"：政策力度大、市场空间大、时间窗口明确
   - "中"：有一定机会但需观察配套政策
   - "低"：政策导向不明确或市场空间有限
3. **policy_window**：识别申报、试点、补贴等关键时间节点
4. **affected_enterprises**：如"航空公司"、"物流企业"、"设备制造商"等

注意事项：
- 只输出 JSON，不要其他任何文字
- investment_opportunities 至少列出 2-3 条具体机会
- 优先量化表述，避免模糊词汇

JSON 输出："""

    def _build_compliance_prompt(self, title: str, content: str, doc_number: Optional[str],
                                  source: str) -> str:
        """构建合规分析 Prompt - 侧重风险预警"""
        field_tags_str = ", ".join(self.field_tags)

        doc_info = f"\n文号：{doc_number}" if doc_number else ""

        return f"""你是一位专注于政策合规和企业风险管理的风控专家，擅长从政策中识别合规要求和风险点。

请从【合规风控视角】分析以下政策文件，重点关注：
1. 合规截止时间和报送要求
2. 处罚措施和风险等级
3. 关键节点和跟踪要求
4. 影响的企业类型和范围

政策要素：
- 标题：{title}
- 发文机关：{source}{doc_info}

正文内容：
{content}

输出要求：必须以下面的 JSON 格式输出，不要有任何其他文字。

{{
  "summary": "合规摘要，200 字以内，突出风险和要求",
  "key_points": ["合规要点 1", "合规要点 2", "合规要点 3"],
  "field_tag": "领域标签（从下面选：{field_tags_str}）",
  "value_score": 4,
  "value_reason": "评分理由（侧重合规重要性）",

  "compliance_deadline": "合规截止时间（如：2026-12-31）",
  "penalty_measures": ["处罚措施 1", "处罚措施 2"],
  "risk_level": "风险等级（高/中/低）",
  "compliance_risks": ["合规风险点 1", "合规风险点 2", "合规风险点 3"],
  "milestone_dates": ["关键节点 1（含日期）", "关键节点 2（含日期）"],
  "reporting_requirements": ["报送要求 1", "报送要求 2"],
  "impact_scope": "影响范围（全国/区域/行业/企业）",
  "impact_duration": "影响周期（短期<1 年/中期 1-3 年/长期>3 年）",
  "affected_enterprises": ["受影响企业类型 1", "受影响企业类型 2"]
}}

分析指引：
1. **compliance_deadline**：提取明确的截止日期，如"2026 年 12 月 31 日前完成整改"
2. **risk_level**：
   - "高"：有明确罚则、涉及核心业务、时间紧迫
   - "中"：有整改要求但时间充裕
   - "低"：指导性要求，无强制约束
3. **penalty_measures**：如"责令整改"、"罚款 X 万元"、"暂停业务"、"纳入失信名单"等
4. **milestone_dates**：如"2026-06-30 前提交方案"、"2026-12-31 中期评估"
5. **reporting_requirements**：如"季度报告"、"年度总结"、"重大事项即时报告"

注意事项：
- 只输出 JSON，不要其他任何文字
- compliance_risks 至少列出 2-3 条具体风险
- 优先提取明确的时间节点和数字

JSON 输出："""

    def _call_llm(self, prompt: str) -> str:
        """调用大模型 API"""
        if self.provider == "dashscope":
            return self._call_dashscope(prompt)
        elif self.provider == "openai":
            return self._call_openai(prompt)
        elif self.provider == "zhipu":
            return self._call_zhipu(prompt)
        else:
            return self._call_dashscope(prompt)

    def _call_dashscope(self, prompt: str) -> str:
        """调用阿里百炼 API - DashScope 原生格式"""
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {DASHSCOPE_API_KEY}"
        }

        # DashScope 原生 API 格式
        data = {
            "model": DASHSCOPE_MODEL,
            "messages": [
                {
                    "role": "system",
                    "content": "你是一位政府咨询领域的专家，专注于发改委相关政策分析。"
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "result_format": "message"
        }

        response = requests.post(
            "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
            headers=headers,
            json=data,
            timeout=60
        )
        
        if response.status_code != 200:
            logger.error(f"DashScope API 错误：{response.status_code} - {response.text}")
            response.raise_for_status()
        
        result = response.json()
        return result["choices"][0]["message"]["content"]

    def _call_openai(self, prompt: str) -> str:
        """调用 OpenAI API"""
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {OPENAI_API_KEY}"
        }

        data = {
            "model": OPENAI_MODEL,
            "messages": [
                {
                    "role": "system",
                    "content": "你是一位政府咨询领域的专家。"
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.3
        }

        response = requests.post(
            f"{OPENAI_BASE_URL}/v1/chat/completions",
            headers=headers,
            json=data,
            timeout=60
        )
        response.raise_for_status()
        result = response.json()
        return result["choices"][0]["message"]["content"]

    def _call_zhipu(self, prompt: str) -> str:
        """调用智谱 AI API"""
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {ZHIPU_API_KEY}"
        }

        data = {
            "model": ZHIPU_MODEL,
            "messages": [
                {
                    "role": "system",
                    "content": "你是一位政府咨询领域的专家。"
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        }

        response = requests.post(
            "https://open.bigmodel.cn/api/paas/v4/chat/completions",
            headers=headers,
            json=data,
            timeout=60
        )
        response.raise_for_status()
        result = response.json()
        return result["choices"][0]["message"]["content"]

    def _parse_general_result(self, result: str) -> dict:
        """解析通用分析结果"""
        try:
            # 清理可能的 markdown 标记
            result = result.strip()
            if result.startswith("```json"):
                result = result[7:]
            if result.endswith("```"):
                result = result[:-3]
            return json.loads(result.strip())
        except json.JSONDecodeError as e:
            logger.error(f"JSON 解析失败：{str(e)}")
            return {}

    def _parse_consulting_result(self, result: str) -> dict:
        """解析咨询分析结果"""
        return self._parse_general_result(result)

    def _parse_investment_result(self, result: str) -> dict:
        """解析投资分析结果"""
        return self._parse_general_result(result)

    def _parse_compliance_result(self, result: str) -> dict:
        """解析合规分析结果"""
        return self._parse_general_result(result)
