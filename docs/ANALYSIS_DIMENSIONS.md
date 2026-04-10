# 政策分析维度说明

## 概述

本系统采用**三层分析维度体系**，从基础分类到决策支持，逐步深入。

---

## 第一层：基础分类维度

用于政策的快速分类和检索。

| 字段 | 说明 | 取值 |
|------|------|------|
| `category` | 领域分类 | `transport`（交通）/ `low_altitude`（低空经济） |
| `region_tag` | 地域标签 | 国家级 / 省级 / 市级 |
| `type_tag` | 政策类型 | 规划 / 意见 / 方案 / 通知 / 办法 |
| `source` | 发布机构 | 发改委 / 交通部 / 民航局 / 地方政府 |
| `level` | 行政级别 | `national` / `provincial` / `city` |

---

## 第二层：咨询分析维度

用于深度政策分析和咨询报告生成。

| 字段 | 说明 | 取值 |
|------|------|------|
| `policy_level` | 政策层级 | 国发 / 发改 / 部委 / 地方 |
| `binding_force` | 约束力 | 强制性 / 指导性 / 鼓励性 |
| `implementation_form` | 落地形式 | 试点 / 全面 / 分阶段 |
| `implementation_difficulty` | 落地难度 | 高 / 中 / 低 |
| `regional_variation` | 地区差异分析 | 文本描述 |
| `core_measures` | 核心措施列表 | JSON 数组 |

**其他第二层字段**：
- `key_points`: 要点列表
- `field_tag`: 领域标签
- `trend_judgment`: 趋势研判
- `value_score`: 价值评分 (1-5)
- `compliance_risks`: 合规风险点
- `investment_opportunities`: 投资机会
- `affected_sectors`: 影响行业
- `superior_policies`: 上位政策
- `supporting_measures`: 配套措施预期
- `immediate_actions`: 立即行动建议
- `monitoring_points`: 跟踪节点

---

## 第三层：决策支持维度（新增）

用于投资决策、合规管理和执行跟踪。

### 1️⃣ 影响评估

| 字段 | 说明 | 取值 |
|------|------|------|
| `impact_scope` | 影响范围 | 全国 / 区域 / 行业 / 企业 |
| `impact_duration` | 影响周期 | 短期 (<1 年) / 中期 (1-3 年) / 长期 (>3 年) |
| `affected_enterprises` | 受影响企业类型 | JSON 数组 |

**示例**：
```json
{
  "impact_scope": "行业",
  "impact_duration": "中期 (1-3 年)",
  "affected_enterprises": ["航空公司", "物流企业", "机场运营商"]
}
```

### 2️⃣ 机会识别

| 字段 | 说明 | 取值 |
|------|------|------|
| `market_size` | 预期市场规模 | 文本描述 |
| `investment_priority` | 投资优先级 | 高 / 中 / 低 |
| `policy_window` | 政策窗口期 | 文本描述 |

**示例**：
```json
{
  "market_size": "预计 2026-2030 年低空经济市场规模达 2 万亿元",
  "investment_priority": "高",
  "policy_window": "2026 年 Q2-Q3 为试点申报窗口期"
}
```

### 3️⃣ 风险预警

| 字段 | 说明 | 取值 |
|------|------|------|
| `compliance_deadline` | 合规截止时间 | 日期字符串 |
| `penalty_measures` | 处罚措施列表 | JSON 数组 |
| `risk_level` | 风险等级 | 高 / 中 / 低 |

**示例**：
```json
{
  "compliance_deadline": "2026-12-31",
  "penalty_measures": ["责令整改", "罚款 10-50 万元", "暂停业务"],
  "risk_level": "中"
}
```

### 4️⃣ 关联分析

| 字段 | 说明 | 取值 |
|------|------|------|
| `related_policies` | 关联政策列表 | JSON 数组 `[{"relation": str, "reference": str}]` |
| `policy_chain` | 政策链条 | 文本描述 |

**关联关系类型**：
- `based_on`: 基于某政策
- `implement`: 落实某政策
- `according_to`: 按照某要求
- `carry_out`: 贯彻某部署
- `document_ref`: 文件引用

**示例**：
```json
{
  "related_policies": [
    {"relation": "based_on", "reference": "交通强国建设纲要"},
    {"relation": "implement", "reference": "国家发改委 2026 年重点工作"}
  ],
  "policy_chain": "上位政策：交通强国建设纲要 → 落实：国家发改委 2026 年重点工作"
}
```

### 5️⃣ 执行跟踪

| 字段 | 说明 | 取值 |
|------|------|------|
| `milestone_dates` | 关键节点日期 | JSON 数组 |
| `reporting_requirements` | 报送要求列表 | JSON 数组 |

**示例**：
```json
{
  "milestone_dates": ["2026-06-30 试点申报截止", "2026-12-31 中期评估"],
  "reporting_requirements": ["季度报告", "年度总结", "重大事项即时报告"]
}
```

---

## 分析模式

系统支持 4 种分析模式，通过 `analysis_mode` 字段区分：

| 模式 | 说明 | 侧重字段 | 适用场景 |
|------|------|----------|----------|
| `general` | 通用分析（快速） | 基础分类 + 通用分析字段 | 普通资讯、评论观点 |
| `consulting` | 咨询深度分析 | 第二层全部字段 | 政府政策、发改委文件 |
| `investment` | 投资机会导向 | 机会识别 + 影响评估 + 市场相关 | 投资研究、市场分析 |
| `compliance` | 合规风险导向 | 风险预警 + 执行跟踪 + 合规相关 | 企业风控、合规管理 |

### 自动模式选择

默认使用 `auto` 模式，根据政策来源站点自动选择：

```python
# 自动模式配置
auto_mode_sites = {
    "ndrc": "consulting",      # 国家发改委 → 咨询模式
    "guizhou": "consulting",   # 贵州省发改委 → 咨询模式
    "mof": "consulting",       # 财政部 → 咨询模式
    "miit": "consulting",      # 工信部 → 咨询模式
}
```

### 手动指定模式

```python
from src.pipeline.analyzer import PolicyAnalyzer

analyzer = PolicyAnalyzer()

# 投资分析模式
policy = analyzer.analyze_policy(policy, mode="investment")

# 合规分析模式
policy = analyzer.analyze_policy(policy, mode="compliance")
```

---

## 使用示例

### 1. 查询高优先级投资机会
```sql
SELECT title, market_size, investment_priority, policy_window
FROM policies
WHERE investment_priority = '高'
  AND analysis_mode IN ('investment', 'consulting')
ORDER BY value_score DESC;
```

### 2. 查询近期合规风险
```sql
SELECT title, compliance_deadline, risk_level, penalty_measures
FROM policies
WHERE compliance_deadline >= date('now')
  AND compliance_deadline <= date('now', '+30 days')
  AND risk_level IN ('高', '中');
```

### 3. 查询政策关联链条
```sql
SELECT title, policy_chain, related_policies
FROM policies
WHERE policy_chain IS NOT NULL
  AND policy_chain != '';
```

---

## 数据库迁移

执行迁移脚本添加新字段：
```bash
cd /path/to/see_ndrc
python migrate_db.py
```

新增 13 个字段：
- `impact_scope`, `impact_duration`, `affected_enterprises`
- `market_size`, `investment_priority`, `policy_window`
- `compliance_deadline`, `penalty_measures`, `risk_level`
- `related_policies`, `policy_chain`
- `milestone_dates`, `reporting_requirements`

---

## 扩展建议

### 未来可增加的分析维度：
1. **量化指标**：投资金额、就业影响、GDP 贡献等
2. **时间序列分析**：政策演变趋势、发布频率
3. **地域对比**：各省市政策密度、力度对比
4. **行业影响矩阵**：政策对各行业的正向/负向影响评分
5. **政策相似度**：基于 NLP 的政策文本相似度分析

---

**版本**: v1.0  
**更新时间**: 2026-04-09
