"""Web 管理界面"""
from fastapi import FastAPI, Request, HTTPException, BackgroundTasks
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from datetime import datetime, timedelta
from typing import Optional, List
import sqlite3
import json
import requests
from pathlib import Path

from ..pipeline.storage import PolicyDatabase
from ..scheduler.jobs import PolicyScheduler
from ..utils.logger import logger

# 创建 FastAPI 应用
app = FastAPI(title="政策监控系统", version="0.1.0")

# 模板配置
templates_dir = Path(__file__).parent.parent.parent / "templates"
templates = Jinja2Templates(directory=str(templates_dir))

# 全局调度器实例
_scheduler: Optional[PolicyScheduler] = None


def get_scheduler() -> PolicyScheduler:
    """获取调度器实例"""
    global _scheduler
    if _scheduler is None:
        _scheduler = PolicyScheduler()
    return _scheduler


# ============== API 数据模型 ==============
class PolicyModel(BaseModel):
    id: int
    title: str
    source: str
    publish_date: Optional[str]
    doc_number: Optional[str]
    url: str
    category: Optional[str]
    site: str
    level: str
    crawl_time: str


class StatsModel(BaseModel):
    total: int
    today: int
    this_week: int
    transport: int
    low_altitude: int
    last_crawl_time: Optional[str]


# ============== 页面路由 ==============
@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """首页 - 仪表盘"""
    db = get_scheduler().db

    # 统计数据
    with sqlite3.connect(db.db_path) as conn:
        conn.row_factory = sqlite3.Row

        # 总数
        total = conn.execute("SELECT COUNT(*) FROM policies").fetchone()[0]

        # 今日
        today = conn.execute(
            "SELECT COUNT(*) FROM policies WHERE DATE(crawl_time) = DATE('now')"
        ).fetchone()[0]

        # 本周
        this_week = conn.execute(
            "SELECT COUNT(*) FROM policies WHERE DATE(crawl_time) >= DATE('now', '-7 days')"
        ).fetchone()[0]

        # 分类统计
        transport = conn.execute(
            "SELECT COUNT(*) FROM policies WHERE category = 'transport'"
        ).fetchone()[0]

        low_altitude = conn.execute(
            "SELECT COUNT(*) FROM policies WHERE category = 'low_altitude'"
        ).fetchone()[0]

        # 最后抓取时间
        last = conn.execute(
            "SELECT MAX(crawl_time) FROM policies"
        ).fetchone()[0]

    return templates.TemplateResponse("index.html", {
        "request": request,
        "stats": {
            "total": total,
            "today": today,
            "this_week": this_week,
            "transport": transport,
            "low_altitude": low_altitude,
            "last_crawl_time": last
        }
    })


@app.get("/policies", response_class=HTMLResponse)
async def policies_page(request: Request, page: int = 1, category: str = "", search: str = ""):
    """政策列表页"""
    db = get_scheduler().db
    per_page = 20
    offset = (page - 1) * per_page

    # 构建查询
    where_clauses = []
    params = []

    if category:
        where_clauses.append("category = ?")
        params.append(category)

    if search:
        where_clauses.append("title LIKE ?")
        params.append(f"%{search}%")

    where_sql = " AND ".join(where_clauses) if where_clauses else "1=1"

    # 查询总数
    with sqlite3.connect(db.db_path) as conn:
        total = conn.execute(
            f"SELECT COUNT(*) FROM policies WHERE {where_sql}", params
        ).fetchone()[0]

        # 查询数据
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            f"""SELECT * FROM policies
                WHERE {where_sql}
                ORDER BY crawl_time DESC
                LIMIT ? OFFSET ?""",
            params + [per_page, offset]
        ).fetchall()

        policies = [dict(row) for row in rows]

    total_pages = (total + per_page - 1) // per_page

    return templates.TemplateResponse("policies.html", {
        "request": request,
        "policies": policies,
        "page": page,
        "total_pages": total_pages,
        "category": category,
        "search": search,
        "categories": ["transport", "low_altitude"]
    })


@app.get("/policy/{policy_id}", response_class=HTMLResponse)
async def policy_detail(request: Request, policy_id: int):
    """政策详情页"""
    db = get_scheduler().db

    with sqlite3.connect(db.db_path) as conn:
        conn.row_factory = sqlite3.Row
        policy = conn.execute(
            "SELECT * FROM policies WHERE id = ?", (policy_id,)
        ).fetchone()

        if not policy:
            raise HTTPException(status_code=404, detail="政策不存在")

        # 解析附件
        attachments = []
        if policy["attachments"]:
            try:
                attachments = json.loads(policy["attachments"])
            except:
                pass

        return templates.TemplateResponse("policy_detail.html", {
            "request": request,
            "policy": dict(policy),
            "attachments": attachments
        })


@app.get("/api/attachment/download")
async def download_attachment(policy_id: int, attach_index: int):
    """下载附件"""
    db = get_scheduler().db

    with sqlite3.connect(db.db_path) as conn:
        conn.row_factory = sqlite3.Row
        policy = conn.execute(
            "SELECT * FROM policies WHERE id = ?", (policy_id,)
        ).fetchone()

        if not policy:
            raise HTTPException(status_code=404, detail="政策不存在")

        # 解析附件
        attachments = []
        if policy["attachments"]:
            try:
                attachments = json.loads(policy["attachments"])
            except:
                pass

        if not attachments or attach_index >= len(attachments):
            raise HTTPException(status_code=404, detail="附件不存在")

        attachment = attachments[attach_index]
        file_url = attachment.get("url")
        file_name = attachment.get("name", "attachment")

        if not file_url:
            raise HTTPException(status_code=404, detail="附件链接无效")

        # 下载文件
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
            response = requests.get(file_url, headers=headers, timeout=30)
            response.raise_for_status()

            # 返回文件 - 使用 URL 编码处理中文文件名
            from urllib.parse import quote
            encoded_filename = quote(file_name.encode('utf-8'))
            return StreamingResponse(
                iter([response.content]),
                media_type="application/octet-stream",
                headers={
                    "Content-Disposition": f"attachment; filename*=UTF-8''{encoded_filename}"
                }
            )
        except Exception as e:
            logger.error(f"下载附件失败：{e}")
            raise HTTPException(status_code=500, detail=f"下载失败：{str(e)}")


@app.get("/crawl", response_class=HTMLResponse)
async def crawl_page(request: Request):
    """手动爬取页面"""
    return templates.TemplateResponse("crawl.html", {
        "request": request,
        "status": "idle"
    })


@app.get("/settings", response_class=HTMLResponse)
async def settings_page(request: Request):
    """设置页面"""
    return templates.TemplateResponse("settings.html", {
        "request": request
    })


# ============== API 接口 ==============
@app.get("/api/stats")
async def get_stats():
    """获取统计数据"""
    db = get_scheduler().db

    with sqlite3.connect(db.db_path) as conn:
        conn.row_factory = sqlite3.Row

        total = conn.execute("SELECT COUNT(*) FROM policies").fetchone()[0]
        today = conn.execute(
            "SELECT COUNT(*) FROM policies WHERE DATE(crawl_time) = DATE('now')"
        ).fetchone()[0]
        this_week = conn.execute(
            "SELECT COUNT(*) FROM policies WHERE DATE(crawl_time) >= DATE('now', '-7 days')"
        ).fetchone()[0]
        transport = conn.execute(
            "SELECT COUNT(*) FROM policies WHERE category = 'transport'"
        ).fetchone()[0]
        low_altitude = conn.execute(
            "SELECT COUNT(*) FROM policies WHERE category = 'low_altitude'"
        ).fetchone()[0]
        last = conn.execute("SELECT MAX(crawl_time) FROM policies").fetchone()[0]

    return {
        "total": total,
        "today": today,
        "this_week": this_week,
        "transport": transport,
        "low_altitude": low_altitude,
        "last_crawl_time": last
    }


@app.get("/api/policies")
async def get_policies(page: int = 1, category: str = "", search: str = ""):
    """获取政策列表"""
    db = get_scheduler().db
    per_page = 20
    offset = (page - 1) * per_page

    where_clauses = []
    params = []

    if category:
        where_clauses.append("category = ?")
        params.append(category)

    if search:
        where_clauses.append("title LIKE ?")
        params.append(f"%{search}%")

    where_sql = " AND ".join(where_clauses) if where_clauses else "1=1"

    with sqlite3.connect(db.db_path) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            f"""SELECT * FROM policies
                WHERE {where_sql}
                ORDER BY crawl_time DESC
                LIMIT ? OFFSET ?""",
            params + [per_page, offset]
        ).fetchall()

        policies = [dict(row) for row in rows]
        total = conn.execute(
            f"SELECT COUNT(*) FROM policies WHERE {where_sql}", params
        ).fetchone()[0]

    return {
        "policies": policies,
        "total": total,
        "page": page,
        "per_page": per_page
    }


@app.post("/api/crawl")
async def trigger_crawl(background_tasks: BackgroundTasks):
    """触发手动爬取"""
    def run_crawl():
        scheduler = get_scheduler()
        scheduler.crawl_job()

    background_tasks.add_task(run_crawl)
    return {"status": "started", "message": "爬取任务已启动"}


@app.get("/api/crawl/status")
async def get_crawl_status():
    """获取爬取状态"""
    # 简化实现，实际应该查询任务状态
    return {"status": "idle", "last_run": "2026-04-09 10:00:00"}
