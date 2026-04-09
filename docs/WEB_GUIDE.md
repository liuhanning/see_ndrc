# Web 管理界面使用指南

## 启动 Web 服务

```bash
cd policy_monitor
python web.py
```

访问 http://localhost:8000

## 页面功能

### 1. 仪表盘 (/)

- 政策总数统计
- 今日/本周抓取数量
- 分类统计（交通、低空经济）
- 最后抓取时间
- 快速操作按钮

### 2. 政策列表 (/policies)

- 搜索政策（按标题）
- 筛选分类（全部、交通、低空经济）
- 分页浏览
- 查看政策详情

### 3. 政策详情 (/policy/{id})

- 政策完整信息
- 原文链接
- 摘要和内容
- 标签和分类

### 4. 手动爬取 (/crawl)

- 一键触发爬取任务
- 实时状态显示
- 爬取配置说明

### 5. 设置 (/settings)

- 爬虫配置
- 关键词配置
- 推送配置
- 系统信息

## API 接口

### GET /api/stats
获取统计数据

```json
{
  "total": 25,
  "today": 5,
  "this_week": 25,
  "transport": 3,
  "low_altitude": 2,
  "last_crawl_time": "2026-04-09T10:00:00"
}
```

### GET /api/policies
获取政策列表

```json
{
  "policies": [...],
  "total": 25,
  "page": 1,
  "per_page": 20
}
```

### POST /api/crawl
触发手动爬取

```json
{
  "status": "started",
  "message": "爬取任务已启动"
}
```

## 技术栈

- **后端**: FastAPI
- **模板**: Jinja2
- **数据库**: SQLite
- **样式**: 原生 CSS

## 注意事项

1. Web 服务默认运行在 8000 端口
2. 需要确保数据库文件存在 (`data/policies.db`)
3. 首次运行前建议先执行一次爬取：`python main.py --once`
