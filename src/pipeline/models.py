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

    # 去重指纹
    @property
    def fingerprint(self) -> str:
        """生成去重指纹"""
        return f"{self.site}:{self.title}:{self.publish_date}"

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
