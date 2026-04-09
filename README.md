# 政策实时监控系统

实时监控国家部委和省市级政府网站，聚焦交通和低空经济政策，每日飞书推送。

## 快速开始

### 安装依赖

```bash
cd policy_monitor
pip install -e .
```

### 配置

```bash
# 复制配置模板（已存在）
# 编辑 config/secrets.yaml 填入飞书 Webhook
```

### 运行

```bash
# 单次测试
python main.py --once

# 定时运行
python main.py

# Web 界面
python web.py
```

### 测试

```bash
python tests/test_all.py
```

## Web 管理界面

启动 Web 服务后访问 http://localhost:8000

### 功能

- **仪表盘**：查看统计数据（总数、今日、本周、分类占比）
- **政策列表**：浏览所有政策，支持搜索和筛选
- **政策详情**：查看政策详细信息和原文链接
- **手动爬取**：立即执行爬取任务
- **设置**：查看系统配置

## 项目结构

```
policy_monitor/
├── src/
│   ├── spiders/      # 爬虫实现
│   │   ├── base.py   # 爬虫基类
│   │   └── ndrc.py   # 国家发改委爬虫
│   ├── pipeline/     # 数据管道
│   │   ├── models.py # 数据模型
│   │   ├── filter.py # 关键词过滤
│   │   └── storage.py # 数据库存储
│   ├── scheduler/    # 定时任务
│   │   └── jobs.py   # 调度器
│   ├── notifier/     # 飞书推送
│   │   └── feishu.py # 飞书机器人
│   └── utils/        # 工具函数
│       ├── config.py # 配置加载
│       └── logger.py # 日志配置
├── config/           # 配置文件
├── tests/            # 测试
├── docs/             # 文档
├── logs/             # 日志目录
└── data/             # 数据目录
```

## 配置说明

### config.yaml

```yaml
spider:
  request_interval: 3        # 请求间隔（秒）
  work_hours: [9, 17]        # 工作时间
  visits_per_day: 2          # 每站每天访问次数

scheduler:
  crawl_times: ["08:00", "14:00"]  # 爬取时间
```

### secrets.yaml

```yaml
feishu:
  webhook_url: "https://open.feishu.cn/open-apis/bot/v2/hook/YOUR_WEBHOOK_URL"
```

## 监控范围

### P0 - MVP（已完成）
- [x] 国家发改委

### P1 - 扩展（待开发）
- [ ] 工信部、财政部、商务部
- [ ] 贵州省发改委 + 9 个地市州
- [ ] 安徽省发改委 + 16 个地市

## 推送示例

```
【政策日报】2026-04-09
━━━━━━━━━━━━━━━━━━━

🔴 国家级 (2 条)
─────────────────
1. 交通运输部：关于推进交通强国建设的指导意见
   文号：交规划发〔2026〕45 号
   链接：https://...

━━━━━━━━━━━━━━━━━━━
共 2 条
```

## 部署

### Docker 部署

```bash
docker-compose up -d
docker-compose logs -f
```

## 文档

- [部署手册](docs/deployment.md)
- [运维手册](docs/runbook.md)

## 开发计划

详见开发计划文档。
