"""国家统计局爬虫"""
import re
from datetime import datetime
from typing import List
from bs4 import BeautifulSoup

from .base import BaseSpider
from ..pipeline.models import Policy
from ..utils.logger import logger


class NDRCSpider(BaseSpider):
    """国家发改委爬虫"""

    name = "ndrc"
    base_url = "https://www.ndrc.gov.cn"
    level = "national"

    # 政策列表页 URL
    list_urls = [
        "https://www.ndrc.gov.cn/xwdt/tzgg/",  # 通知公告
        "https://www.ndrc.gov.cn/xwdt/zfbw/",  # 部委发布
    ]

    def get_list_urls(self) -> List[str]:
        """获取列表页 URL 列表"""
        return self.list_urls

    def parse_list(self, html: str) -> List[dict]:
        """解析列表页"""
        soup = BeautifulSoup(html, "html.parser")
        items = []

        # 国家发改委列表页常见结构
        # 需要根据实际页面结构调整选择器
        links = soup.select("ul.list20220919 li, ul.list li, div.list li")

        for link in links:
            try:
                a_tag = link.find("a")
                if not a_tag:
                    continue

                title = a_tag.get("title", "").strip()
                url = a_tag.get("href", "").strip()

                # 提取日期
                date_span = link.find("span", class_="date")
                if not date_span:
                    date_span = link.find("span")

                publish_date = ""
                if date_span:
                    date_text = date_span.get_text(strip=True)
                    # 尝试解析多种日期格式
                    date_match = re.search(r"(\d{4}-\d{2}-\d{2})|(\d{4} 年\d{2} 月\d{2} 日)", date_text)
                    if date_match:
                        publish_date = date_match.group(0)

                if title and url:
                    items.append({
                        "title": title,
                        "url": url,
                        "publish_date": publish_date
                    })
            except Exception as e:
                logger.warning(f"解析列表项失败：{e}")
                continue

        return items

    def parse_detail(self, html: str, url: str, list_title: str = None) -> Policy:
        """解析详情页

        Args:
            html: 详情页 HTML
            url: 详情页 URL
            list_title: 列表页提取的标题（优先使用）

        Returns:
            Policy 对象
        """
        soup = BeautifulSoup(html, "html.parser")

        # 优先使用列表页提取的标题
        title = list_title or ""

        # 如果列表页没有标题，尝试从详情页提取
        if not title:
            # 尝试 1: h1 标签
            h1 = soup.find("h1")
            if h1:
                title = h1.get_text(strip=True)

            # 尝试 2: div.tit
            if not title:
                tit_div = soup.find("div", class_="tit")
                if tit_div:
                    title = tit_div.get_text(strip=True)

            # 尝试 3: title 标签
            if not title:
                title_tag = soup.find("title")
                if title_tag:
                    title = title_tag.get_text(strip=True)
                    # 去除网站后缀
                    if "_" in title:
                        title = title.split("_")[0].strip()

        if not title:
            title = "未知标题"

        # 提取文号
        doc_number = ""
        doc_number_tag = soup.find(string=re.compile(r"〔\d{4}〕\d+ 号|[\[\(]\d{4}[\]\)]\d+ 号"))
        if doc_number_tag:
            doc_number = doc_number_tag.strip()

        # 提取发布日期
        publish_date = ""
        date_pattern = re.compile(r"(\d{4} 年\d{1,2} 月\d{1,2} 日)|(\d{4}-\d{1,2}-\d{1,2})")

        # 尝试从 meta 标签提取
        meta_date = soup.find("meta", attrs={"name": "publishDate"})
        if meta_date and meta_date.get("content"):
            publish_date = meta_date["content"]
        else:
            # 从正文中查找
            date_match = date_pattern.search(html[:2000])  # 只在前 2000 字符查找
            if date_match:
                publish_date = date_match.group(0)

        # 提取来源
        source = "国家发展和改革委员会"
        meta_source = soup.find("meta", attrs={"name": "contentSource"})
        if meta_source and meta_source.get("content"):
            source = meta_source["content"]

        # 提取正文
        content_tag = soup.find("div", class_="TRS_Editor") or soup.find("div", id="content")
        content = ""
        attachments = []

        if content_tag:
            # 提取纯文本
            content = content_tag.get_text(separator='\n', strip=True)

            # 提取附件
            for a_tag in content_tag.find_all('a', href=True):
                href = a_tag.get('href', '')
                text = a_tag.get_text(strip=True)
                download_attr = a_tag.get('download', '')

                is_attachment = (
                    download_attr or
                    any(ext in href.lower() for ext in ['.pdf', '.doc', '.docx', '.xls', '.xlsx', '.zip'])
                )

                if is_attachment and href:
                    if href.startswith('./'):
                        full_url = url.rsplit('/', 1)[0] + '/' + href[1:]
                    elif not href.startswith('http'):
                        full_url = url.rsplit('/', 1)[0] + '/' + href
                    else:
                        full_url = href

                    attachments.append({
                        'name': download_attr or text or '附件',
                        'url': full_url
                    })

        # 提取摘要
        summary = ""
        summary_tag = soup.find("meta", attrs={"name": "description"})
        if summary_tag and summary_tag.get("content"):
            summary = summary_tag["content"]
        elif content:
            summary = content[:200] + "..." if len(content) > 200 else content

        # 附件通过 attachments 字段单独存储，不添加到内容中
        return Policy(
            title=title,
            source=source,
            publish_date=publish_date,
            doc_number=doc_number,
            url=url,
            summary=summary,
            content=content[:5000] if content else None,  # 限制长度
            attachments=attachments,  # 传递附件列表
            site=self.name,
            level=self.level
        )
