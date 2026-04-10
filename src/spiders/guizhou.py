"""贵州省发改委爬虫"""
import re
from typing import List, Optional
from datetime import datetime
from bs4 import BeautifulSoup

from .base import BaseSpider
from ..pipeline.models import Policy
from ..utils.logger import logger


class GuizhouSpider(BaseSpider):
    """贵州省发改委爬虫"""

    name = "guizhou"
    base_url = "https://fgw.guizhou.gov.cn"
    level = "provincial"

    def get_list_urls(self) -> List[str]:
        """获取列表页 URL 列表"""
        # 通知公告栏目，最多爬取 10 页
        urls = []
        for i in range(10):
            if i == 0:
                urls.append(f"{self.base_url}/fggz/tzgg/")
            else:
                # 分页格式：/fggz/tzgg/index_{page}.html
                urls.append(f"{self.base_url}/fggz/tzgg/index_{i+1}.html")
        return urls

    def parse_list(self, html: str) -> List[dict]:
        """解析列表页"""
        soup = BeautifulSoup(html, 'html.parser')
        items = []

        # 查找所有政策列表项
        # 结构：<li><a title="..." href="...">标题</a><span>日期</span></li>
        for li in soup.select('.NewsList li, .list li, ul li'):
            a = li.find('a', href=True)
            span = li.find('span')

            if not a:
                continue

            title = a.get_text(strip=True)
            href = a.get('href', '')
            date_str = span.get_text(strip=True) if span else ""

            # 跳过空标题或太短的链接
            if not title or len(title) < 5:
                continue

            # 跳过非政策页面（如"通知公告"栏目链接）
            if title in ['通知公告', '首页']:
                continue

            # 解析日期
            publish_date = None
            if date_str:
                try:
                    publish_date = datetime.strptime(date_str, '%Y-%m-%d').strftime('%Y-%m-%d')
                except ValueError:
                    try:
                        publish_date = datetime.strptime(date_str, '%Y/%m/%d').strftime('%Y-%m-%d')
                    except ValueError:
                        pass

            # 拼接完整 URL
            if href.startswith('./'):
                href = self.base_url + href[1:]
            elif not href.startswith('http'):
                href = self.base_url + href

            # 只保留贵州发改委网站本身的链接，过滤外部链接
            if not href.startswith(self.base_url):
                logger.debug(f"跳过外部链接：{href}")
                continue

            items.append({
                'title': title,
                'url': href,
                'publish_date': publish_date,
            })

        logger.info(f"解析到 {len(items)} 条政策")
        return items

    def parse_detail(self, html: str, url: str, list_title: str = "") -> Optional[Policy]:
        """解析详情页"""
        soup = BeautifulSoup(html, 'html.parser')

        # 验证是否是有效的政策详情页
        # 检查是否有政策文章的特征
        has_article = (
            soup.find('meta', attrs={'name': 'ArticleTitle'}) or
            soup.find('meta', attrs={'name': 'PubDate'}) or
            soup.find('meta', attrs={'name': 'ContentSource'}) or
            soup.find('div', class_='trs_editor_view') or
            soup.find('div', class_='TRS_Editor')
        )

        if not has_article:
            logger.warning(f"无效的详情页：{url}")
            return None

        # 提取标题 - 优先从详情页提取，否则使用列表页标题
        title = None

        # 尝试 1: meta 标签
        meta_title = soup.find('meta', attrs={'name': 'ArticleTitle'})
        if meta_title and meta_title.get('content'):
            title = meta_title['content']

        # 尝试 2: h1 标签
        if not title:
            h1 = soup.find('h1')
            if h1:
                title = h1.get_text(strip=True)

        # 尝试 3: title 标签
        if not title:
            title_tag = soup.find('title')
            if title_tag:
                title = title_tag.get_text(strip=True)

        # 清理标题
        if title:
            for keyword in ['贵州省发展和改革委员会', '通知公告', '发改委']:
                title = title.replace(keyword, '')
            title = title.strip()

        if not title or len(title) < 2:
            title = list_title

        # 提取发布日期 - 从 meta 标签
        publish_date = None
        meta_pubdate = soup.find('meta', attrs={'name': 'PubDate'})
        if meta_pubdate and meta_pubdate.get('content'):
            date_str = meta_pubdate['content'].split()[0]  # 只取日期部分
            try:
                publish_date = datetime.strptime(date_str, '%Y-%m-%d').strftime('%Y-%m-%d')
            except ValueError:
                pass

        # 如果 meta 没有，尝试从正文中匹配
        if not publish_date:
            date_patterns = [
                r'(\d{4}[-年]\d{1,2}[-月]\d{1,2}[日]?)',
                r'(\d{4}/\d{1,2}/\d{1,2})',
            ]
            for pattern in date_patterns:
                date_match = re.search(pattern, html)
                if date_match:
                    date_str = date_match.group(1).replace('年', '-').replace('月', '-').replace('日', '')
                    try:
                        publish_date = datetime.strptime(date_str, '%Y-%m-%d').strftime('%Y-%m-%d')
                        break
                    except ValueError:
                        pass

        # 提取文号
        doc_number = None
        doc_patterns = [
            r'黔[\u4e00-\u9fa5]*〔\d{4}〕\d+ 号',
            r'(\d{4})\s*年第\s*\d+\s*号',
        ]
        for pattern in doc_patterns:
            match = re.search(pattern, html)
            if match:
                doc_number = match.group(0)
                break

        # 提取来源 - 从 meta 标签或 div 隐藏字段
        source = "贵州省发改委"

        # 尝试 1: 从隐藏的 div 获取（更可靠）
        source_div = soup.find('div', id='NewsArticleSource')
        if source_div and source_div.get_text(strip=True):
            source = source_div.get_text(strip=True)

        # 尝试 2: 从 meta 标签获取
        if source == "贵州省发改委":
            meta_source = soup.find('meta', attrs={'name': 'ContentSource'})
            if meta_source and meta_source.get('content'):
                source_content = meta_source['content'].strip()
                # 清理可能的 JavaScript 代码
                if source_content and not source_content.startswith('var') and "'" not in source_content:
                    source = source_content

        # 尝试 3: 从正文中查找（如果有"来源："字样）
        if source == "贵州省发改委":
            for p_tag in soup.find_all('p'):
                text = p_tag.get_text(strip=True)
                if text.startswith('来源：') or '来源：' in text:
                    source = text.split('来源：')[-1].strip()[:50]
                    break

        # 提取正文内容 - 保留 HTML 结构用于提取附件
        content_html = ""
        content_text = ""
        content_div = soup.find('div', class_='trs_editor_view') or soup.find('div', class_='TRS_Editor') or soup.find('div', id='content')

        if content_div:
            # 只提取 p 标签的正文内容，过滤页脚和导航
            paragraphs = []
            for p_tag in content_div.find_all('p'):
                text = p_tag.get_text(strip=True)
                # 过滤掉包含"主办单位"、"ICP"、"地址"等页脚信息的段落
                if text and not any(keyword in text for keyword in ['主办单位', 'ICP 备', '贵公网安备', '网站标识码', '技术支持', '地址：', '联系电话', '信访举报']):
                    # 过滤掉太短的文本（可能是空白或分隔符）
                    if len(text) > 5:
                        paragraphs.append(text)
            content_text = '\n'.join(paragraphs)
            # 保留原始 HTML（用于提取附件）
            content_html = str(content_div)

        # 提取附件
        attachments = []
        if content_div:
            for a_tag in content_div.find_all('a', href=True):
                href = a_tag.get('href', '')
                text = a_tag.get_text(strip=True)
                download_attr = a_tag.get('download', '')

                # 检查是否是附件链接
                is_attachment = (
                    download_attr or  # 有 download 属性
                    any(ext in href.lower() for ext in ['.pdf', '.doc', '.docx', '.xls', '.xlsx', '.zip']) or
                    '附件' in text or '下载' in text
                )

                if is_attachment and href:
                    # 拼接完整 URL
                    if href.startswith('./'):
                        full_url = url.replace(url.split('/')[-1], '') + href[1:]
                    elif not href.startswith('http'):
                        full_url = url.rsplit('/', 1)[0] + '/' + href
                    else:
                        full_url = href

                    attachments.append({
                        'name': download_attr or text or '附件',
                        'url': full_url
                    })

        # 提取摘要（前 200 字）
        summary = content_text[:200] + '...' if len(content_text) > 200 else content_text

        # 内容直接使用正文文本（附件通过 attachments 字段单独存储）
        final_content = content_text

        return Policy(
            title=title,
            source=source,
            publish_date=publish_date,
            doc_number=doc_number,
            url=url,
            summary=summary,
            content=final_content,
            attachments=attachments,  # 传递附件列表
            category="",  # 由过滤器后续填充
            tags=[],
            site="guizhou_drc",
            level=self.level,
            crawl_time=datetime.now(),
        )
