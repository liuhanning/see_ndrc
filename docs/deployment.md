# 部署手册

## 前置要求

- Python 3.11+
- 或 Docker + Docker Compose

## 方式一：本地运行

### 1. 安装依赖

```bash
cd policy_monitor
pip install -e .
```

### 2. 配置文件

```bash
# 创建配置
cp config/config.example.yaml config/config.yaml
cp config/secrets.example.yaml config/secrets.yaml
```

### 3. 配置飞书机器人

1. 在飞书中创建群聊
2. 添加机器人：群设置 → 机器人 → 添加自定义机器人
3. 获取 Webhook URL
4. 编辑 `config/secrets.yaml`，填入 Webhook URL

```yaml
feishu:
  webhook_url: "https://open.feishu.cn/open-apis/bot/v2/hook/YOUR_WEBHOOK_URL"
```

### 4. 运行

```bash
# 单次测试
python main.py --once

# 定时运行
python main.py
```

## 方式二：Docker 部署

### 1. 配置文件

```bash
cp config/config.example.yaml config/config.yaml
cp config/secrets.example.yaml config/secrets.yaml
# 编辑 config/secrets.yaml 填入飞书 Webhook
```

### 2. 启动

```bash
docker-compose up -d
```

### 3. 查看日志

```bash
docker-compose logs -f
```

### 4. 停止

```bash
docker-compose down
```

## 配置说明

### config.yaml

```yaml
spider:
  request_interval: 3        # 请求间隔（秒），避免触发反爬
  work_hours: [9, 17]        # 工作时间，只在 9-17 点访问
  visits_per_day: 2          # 每站每天访问次数

notifier:
  enabled: true              # 是否启用推送
  push_time: "17:30"         # 推送时间

scheduler:
  enabled: true              # 是否启用定时任务
  crawl_times: ["08:00", "14:00"]  # 爬取时间
```

## 数据持久化

- 数据库：`data/policies.db`
- 日志：`logs/policy_monitor.log`

Docker 部署时会自动挂载到宿主机目录。

## 故障排查

### 飞书推送失败

1. 检查 Webhook URL 是否正确
2. 检查机器人是否在群内
3. 查看日志：`docker-compose logs`

### 爬取失败

1. 检查网络连接
2. 检查 robots.txt 是否允许
3. 降低请求频率：`spider.request_interval: 5`

### 无政策数据

1. 检查关键词配置 `config/keywords.yaml`
2. 查看日志确认爬取成功
3. 手动运行测试：`python main.py --once`
