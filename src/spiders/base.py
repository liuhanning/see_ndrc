"""基础爬虫抽象类"""
import time
import random
from abc import ABC, abstractmethod
from typing import List, Optional
from urllib.parse import urlparse, urljoin
from urllib.robotparser import RobotFileParser

import requests
from tenacity import retry, stop_after_attempt, wait_exponential

from ..utils.config import config
from ..utils.logger import logger
from ..pipeline.models import Policy


class BaseSpider(ABC):
    """爬虫基类"""

    # 子类需重写这些属性
    name: str = "base"
    base_url: str = ""
    level: str = "local"

    def __init__(self):
        self.session = requests.Session()
        self._robots_cache = {}
        self._last_request_time = 0

        # 配置
        spider_config = config.spider_config
        self.request_interval = spider_config.get("request_interval", 3)
        self.request_timeout = spider_config.get("request_timeout", 30)
        self.respect_robots = spider_config.get("respect_robots", False)
        self.user_agents = spider_config.get("user_agents", [])

        # 设置默认 UA
        self.session.headers.update({
            "User-Agent": random.choice(self.user_agents) if self.user_agents else
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        })

        logger.info(f"初始化爬虫：{self.name}, base_url: {self.base_url}")

    def _respect_robots(self, url: str) -> bool:
        """检查 robots.txt 是否允许访问"""
        # 如果配置为不遵守 robots.txt，直接返回 True
        if not self.respect_robots:
            return True

        parsed = urlparse(url)
        robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"

        if robots_url not in self._robots_cache:
            rp = RobotFileParser()
            try:
                rp.set_url(robots_url)
                rp.read()
                self._robots_cache[robots_url] = rp
            except Exception as e:
                logger.warning(f"无法读取 robots.txt: {robots_url}, 默认允许访问")
                return True

        return self._robots_cache[robots_url].can_fetch(self.session.headers["User-Agent"], url)

    def _rate_limit(self):
        """请求频率限制"""
        now = time.time()
        elapsed = now - self._last_request_time
        if elapsed < self.request_interval:
            sleep_time = self.request_interval - elapsed
            time.sleep(sleep_time)
        self._last_request_time = time.time()

    def _get(self, url: str, **kwargs) -> Optional[requests.Response]:
        """发送 GET 请求"""
        # 检查 robots.txt
        if not self._respect_robots(url):
            logger.warning(f"robots.txt 禁止访问：{url}")
            return None

        # 频率限制
        self._rate_limit()

        # 随机 UA 轮换
        if self.user_agents:
            self.session.headers["User-Agent"] = random.choice(self.user_agents)

        return self._request_with_retry("GET", url, **kwargs)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True
    )
    def _request_with_retry(self, method: str, url: str, **kwargs) -> requests.Response:
        """带重试的 HTTP 请求"""
        kwargs.setdefault("timeout", self.request_timeout)

        response = self.session.request(method, url, **kwargs)

        # 确保正确的编码（政府网站常用 GBK 或 UTF-8）
        # 先尝试使用 apparent_encoding 自动检测
        if response.apparent_encoding:
            response.encoding = response.apparent_encoding
        else:
            # 如果检测失败，尝试从 headers 或默认 UTF-8
            response.encoding = 'utf-8'

        # 检测反爬
        if response.status_code == 403:
            raise AntiCrawlError(f"403 Forbidden: {url}")
        if response.status_code == 429:
            raise AntiCrawlError(f"429 Too Many Requests: {url}")

        response.raise_for_status()
        return response

    def _join_url(self, base: str, url: str) -> str:
        """拼接完整 URL"""
        if url.startswith("http"):
            return url
        return urljoin(base, url)

    @abstractmethod
    def parse_list(self, html: str) -> List[dict]:
        """解析列表页

        Args:
            html: 列表页 HTML

        Returns:
            包含标题、链接、日期等信息的字典列表
        """
        pass

    @abstractmethod
    def parse_detail(self, html: str, url: str) -> Policy:
        """解析详情页

        Args:
            html: 详情页 HTML
            url: 详情页 URL

        Returns:
            Policy 对象
        """
        pass

    @abstractmethod
    def get_list_urls(self) -> List[str]:
        """获取列表页 URL 列表"""
        pass

    def crawl(self, max_pages: int = 5) -> List[Policy]:
        """执行爬取

        Args:
            max_pages: 最多爬取的页数

        Returns:
            Policy 对象列表
        """
        logger.info(f"开始爬取 {self.name}")
        policies = []

        urls = self.get_list_urls()[:max_pages]
        for i, url in enumerate(urls):
            logger.info(f"爬取列表页 {i+1}/{len(urls)}: {url}")

            try:
                response = self._get(url)
                if response is None:
                    continue

                items = self.parse_list(response.text)
                logger.info(f"解析到 {len(items)} 条政策")

                # 解析详情页
                for item in items:
                    detail_url = self._join_url(url, item.get("url", ""))
                    list_title = item.get("title", "")
                    try:
                        detail_response = self._get(detail_url)
                        if detail_response:
                            # 传递列表页标题
                            policy = self.parse_detail(detail_response.text, detail_url, list_title)
                            if policy:
                                policies.append(policy)
                    except Exception as e:
                        logger.error(f"解析详情页失败 {detail_url}: {e}")

            except Exception as e:
                logger.error(f"爬取列表页失败 {url}: {e}")
                continue

        logger.info(f"爬取完成，共 {len(policies)} 条政策")
        return policies


class AntiCrawlError(Exception):
    """反爬异常"""
    pass
