# 政策实时监控系统 - 项目总结

## 项目概述

构建一个自动化的政策情报监控系统，实时追踪政府网站发布的交通和低空经济相关政策。

**项目位置**: `D:\worksapces\see_fgw\policy_monitor`

---

## 已完成功能

### 1. 爬虫系统 ✅

| 功能 | 状态 | 说明 |
|------|------|------|
| 基础爬虫框架 | ✅ | 支持反爬、限流、重试 |
| 国家发改委爬虫 | ✅ | 已实现，可正常抓取 |
| 贵州省发改委爬虫 | ✅ | 已实现，可正常抓取 |
| robots.txt 配置 | ✅ | 可配置是否遵守 |
| 请求频率限制 | ✅ | 默认 3 秒间隔 |
| User-Agent 轮换 | ✅ | 3 个浏览器 UA |
| 自动重试机制 | ✅ | 3 次重试，指数退避 |

### 2. 数据处理 ✅

| 功能 | 状态 | 说明 |
|------|------|------|
| 关键词过滤 | ✅ | 交通 25 个 + 低空经济 17 个关键词 |
| 去重模块 | ✅ | 基于标题 + 日期 + 站点指纹 |
| 数据存储 | ✅ | SQLite 数据库 |
| 政策分类 | ✅ | transport / low_altitude |

### 3. 推送系统 ✅

| 功能 | 状态 | 说明 |
|------|------|------|
| 飞书机器人 | ✅ | 需配置 Webhook URL |
| 每日汇总推送 | ✅ | 按国家级/省级/市级分组 |
| 测试消息 | ✅ | 可发送测试通知 |

### 4. 定时任务 ✅

| 功能 | 状态 | 说明 |
|------|------|------|
| APScheduler | ✅ | 后台调度器 |
| 定时爬取 | ✅ | 默认 08:00 和 14:00 |
| 工作时间约束 | ✅ | 09:00-17:00 访问政府网站 |

### 5. Web 管理界面 ✅

| 页面 | 路径 | 状态 |
|------|------|------|
| 仪表盘 | `/` | ✅ 统计数据、快速操作 |
| 政策列表 | `/policies` | ✅ 搜索、筛选、分页 |
| 政策详情 | `/policy/{id}` | ✅ 详细信息、原文链接 |
| 手动爬取 | `/crawl` | ✅ 一键触发 |
| 设置 | `/settings` | ✅ 系统配置查看 |
| API 文档 | `/docs` | ✅ Swagger 自动生成 |

### 6. API 接口 ✅

```
GET  /api/stats          - 获取统计数据
GET  /api/policies       - 获取政策列表（支持分页、搜索、筛选）
POST /api/crawl          - 触发手动爬取
GET  /api/crawl/status   - 获取爬取状态
```

---

## 技术栈

| 层级 | 技术 |
|------|------|
| 语言 | Python 3.11+ |
| 爬虫 | Requests + BeautifulSoup |
| Web | FastAPI + Jinja2 |
| 数据库 | SQLite |
| 调度 | APScheduler |
| 推送 | 飞书 Webhook |

---

## 项目结构

```
policy_monitor/
├── src/
│   ├── spiders/          # 爬虫模块
│   │   ├── base.py       # 爬虫基类
│   │   └── ndrc.py       # 国家发改委爬虫
│   ├── pipeline/         # 数据处理
│   │   ├── models.py     # Policy 数据模型
│   │   ├── filter.py     # 关键词过滤
│   │   └── storage.py    # SQLite 存储
│   ├── scheduler/        # 定时任务
│   │   └── jobs.py       # 调度器
│   ├── notifier/         # 推送
│   │   └── feishu.py     # 飞书机器人
│   ├── utils/            # 工具
│   │   ├── config.py     # 配置加载
│   │   └── logger.py     # 日志
│   └── web/              # Web 应用
│       └── app.py        # FastAPI 应用
├── templates/            # HTML 模板
│   ├── base.html         # 基础模板
│   ├── index.html        # 仪表盘
│   ├── policies.html     # 政策列表
│   ├── policy_detail.html # 政策详情
│   ├── crawl.html        # 手动爬取
│   └── settings.html     # 设置
├── config/               # 配置文件
│   ├── config.yaml       # 主配置
│   ├── secrets.yaml      # 敏感配置（Webhook）
│   └── keywords.yaml     # 关键词配置
├── docs/                 # 文档
├── data/                 # 数据库
├── logs/                 # 日志
├── tests/                # 测试
├── main.py               # 主程序
├── web.py                # Web 启动
├── pyproject.toml        # 项目配置
└── README.md             # 使用说明
```

---

## 快速开始

### 1. 安装依赖

```bash
cd policy_monitor
pip install -e .
```

### 2. 配置飞书 Webhook（可选）

编辑 `config/secrets.yaml`：

```yaml
feishu:
  webhook_url: "https://open.feishu.cn/open-apis/bot/v2/hook/YOUR_WEBHOOK_URL"
```

### 3. 运行爬虫

```bash
# 单次测试
python main.py --once

# 定时运行（后台）
python main.py
```

### 4. 启动 Web 界面

```bash
python web.py
```

访问：
- Web 界面：http://localhost:8080
- API 文档：http://localhost:8080/docs

### 5. 运行测试

```bash
python tests/test_all.py
```

---

## 配置说明

### config.yaml

```yaml
spider:
  request_interval: 3        # 请求间隔（秒）
  work_hours: [9, 17]        # 工作时间
  respect_robots: false      # 是否遵守 robots.txt

scheduler:
  crawl_times: ["08:00", "14:00"]  # 爬取时间
```

### keywords.yaml

```yaml
transport:
  level1: [交通，运输，物流，铁路，公路，...]
  level2: [轨道交通，智慧交通，交通强国，...]

low_altitude:
  level1: [低空，无人机，eVTOL，通用航空，...]
  level2: [低空经济，低空飞行，低空空域，...]

policy_type:
  - 规划 - 意见 - 方案 - 通知 - 办法
```

匹配逻辑：`(交通 OR 低空经济) AND 政策类型`

---

## 测试结果

### 爬虫测试

```
抓取到 25 条政策
去重后 25 条
保存成功 25/25
```

### 关键词过滤测试

```
[OK] "交通强国建设纲要" → 匹配 [transport]
[OK] "低空经济高质量发展" → 匹配 [low_altitude]
[OK] "交通运输部春运工作" → 匹配 [transport]
[FAIL] "教育部工作计划" → 不匹配（正确）
[FAIL] "财政部预算安排" → 不匹配（正确）
```

### Web API 测试

```
GET /api/stats → 200
{
  "total": 25,
  "today": 25,
  "this_week": 25,
  "transport": 0,
  "low_altitude": 0
}
```

---

## 待扩展功能（P1 阶段）

### 1. 新增部委爬虫

- [ ] 工信部 (miit.gov.cn)
- [ ] 财政部 (mof.gov.cn)
- [ ] 商务部 (mofcom.gov.cn)

### 2. 省级爬虫

- [x] 贵州省发改委
- [ ] 安徽省发改委

### 3. 地市级爬虫

- [ ] 贵州 9 个地市州
- [ ] 安徽 16 个地市

### 4. 增强功能

- [ ] 代理池集成（反爬 Level 2）
- [ ] Playwright 支持（动态网站）
- [ ] 政策摘要 AI 生成
- [ ] Excel 导出
- [ ] 政策关联分析

---

## 故障排查

### 飞书推送失败

检查 `config/secrets.yaml` 中的 Webhook URL 是否正确。

测试：
```bash
curl -X POST "YOUR_WEBHOOK_URL" \
  -H "Content-Type: application/json" \
  -d '{"msg_type":"text","content":{"text":"test"}}'
```

### 爬虫 403

1. 增加请求间隔：`spider.request_interval: 5`
2. 检查工作时间配置
3. 启用代理池（P1）

### 端口被占用

编辑 `web.py` 修改端口：
```python
uvicorn.run(..., port=8080)  # 改为其他端口
```

---

## 文档

- `README.md` - 快速开始
- `docs/deployment.md` - 部署手册
- `docs/runbook.md` - 运维手册
- `docs/WEB_GUIDE.md` - Web 界面使用指南
- `docs/MVP_COMPLETE.md` - MVP 完成总结

---

## 学习记录

详见 `docs/` 目录下的文档。

---

**创建时间**: 2026-04-09
**版本**: v0.1.0
**状态**: MVP 完成，可投入使用
