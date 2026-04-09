# 运维手册

## 日常运维

### 查看运行状态

```bash
# Docker
docker-compose ps

# 查看进程
ps aux | grep policy
```

### 查看日志

```bash
# 实时日志
docker-compose logs -f

# 最近 100 行
docker-compose logs --tail=100

# 查看特定时间
docker-compose logs --since="2024-01-01T00:00:00"
```

### 手动触发爬取

```bash
docker-compose exec policy-monitor python main.py --once
```

### 重启服务

```bash
docker-compose restart
```

## 监控告警

### 健康检查

```bash
curl http://localhost:8000/health  # 待实现
```

### 日志告警

监控日志中的关键字：
- `ERROR` - 错误
- `403 Forbidden` - 反爬
- `429 Too Many Requests` - 频率限制

### 数据监控

```sql
-- 查看今日抓取数量
SELECT COUNT(*) FROM policies WHERE DATE(crawl_time) = DATE('now');

-- 查看各站点抓取情况
SELECT site, COUNT(*) FROM policies GROUP BY site;

-- 查看分类统计
SELECT category, COUNT(*) FROM policies GROUP BY category;
```

## 数据备份

```bash
# 备份数据库
cp data/policies.db data/policies.db.bak.$(date +%Y%m%d)

# 压缩备份
tar -czf policy_monitor_backup_$(date +%Y%m%d).tar.gz data/ logs/
```

## 常见问题

### 问题 1：飞书推送失败

**现象**：日志显示推送失败

**解决**：
1. 检查 Webhook URL 是否正确
2. 检查机器人配置
3. 测试 Webhook：
   ```bash
   curl -X POST "YOUR_WEBHOOK_URL" \
     -H "Content-Type: application/json" \
     -d '{"msg_type":"text","content":{"text":"test"}}'
   ```

### 问题 2：爬虫 403

**现象**：日志显示 403 Forbidden

**解决**：
1. 增加请求间隔：`spider.request_interval: 5`
2. 检查工作时间配置
3. 启用代理池（P1 阶段）

### 问题 3：数据库锁定

**现象**：SQLite 数据库锁定错误

**解决**：
1. 重启服务
2. 删除 `data/policies.db` 重启（会丢失数据）
3. 迁移到 PostgreSQL（P1 阶段）

### 问题 4：无政策匹配

**现象**：爬取成功但无政策推送

**解决**：
1. 检查关键词配置
2. 手动测试关键词匹配：
   ```python
   from src.pipeline.filter import KeywordFilter
   f = KeywordFilter()
   print(f.match("交通运输部关于推进交通强国建设的意见"))
   ```

## 性能优化

### 调整并发

修改 `src/scheduler/jobs.py` 增加并发支持。

### 增加缓存

实现页面缓存，避免重复爬取。

### 数据库优化

定期清理旧数据：
```sql
DELETE FROM policies WHERE crawl_time < DATE('now', '-180 days');
```

## 日志清理

```bash
# 清理 30 天前的日志
find logs/ -name "*.log.*" -mtime +30 -delete
```
