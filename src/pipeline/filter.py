"""关键词过滤模块"""
import re
from typing import List, Optional, Tuple

from ..utils.config import config
from ..utils.logger import logger
from .models import Policy


class KeywordFilter:
    """关键词过滤器"""

    def __init__(self):
        self.keywords = config.keywords
        self._compile_keywords()

    def _compile_keywords(self):
        """预编译关键词正则"""
        self.transport_level1 = self.keywords.get("transport", {}).get("level1", [])
        self.transport_level2 = self.keywords.get("transport", {}).get("level2", [])
        self.low_altitude_level1 = self.keywords.get("low_altitude", {}).get("level1", [])
        self.low_altitude_level2 = self.keywords.get("low_altitude", {}).get("level2", [])
        self.policy_types = self.keywords.get("policy_type", [])

        # 合并所有交通关键词
        self.transport_keywords = (
            self.transport_level1 + self.transport_level2
        )
        # 合并所有低空经济关键词
        self.low_altitude_keywords = (
            self.low_altitude_level1 + self.low_altitude_level2
        )
        # 所有行业关键词
        self.industry_keywords = self.transport_keywords + self.low_altitude_keywords

        logger.info(f"加载关键词：交通 {len(self.transport_keywords)} 个，"
                   f"低空经济 {len(self.low_altitude_keywords)} 个，"
                   f"政策类型 {len(self.policy_types)} 个")

    def match(self, text: str) -> Tuple[bool, Optional[str], List[str]]:
        """匹配关键词

        Args:
            text: 待匹配文本

        Returns:
            (是否匹配，分类，匹配的关键词列表)
        """
        if not text:
            return False, None, []

        # 匹配行业关键词
        industry_matches = []
        for kw in self.transport_keywords:
            if kw in text:
                industry_matches.append(kw)

        low_altitude_matches = []
        for kw in self.low_altitude_keywords:
            if kw in text:
                low_altitude_matches.append(kw)

        # 匹配政策类型关键词
        policy_matches = []
        for kw in self.policy_types:
            if kw in text:
                policy_matches.append(kw)

        # 判断是否匹配：(交通 OR 低空经济) AND 政策类型
        has_industry = len(industry_matches) > 0 or len(low_altitude_matches) > 0
        has_policy_type = len(policy_matches) > 0

        if has_industry and has_policy_type:
            # 确定分类
            if low_altitude_matches:
                category = "low_altitude"
                matched = list(set(low_altitude_matches + policy_matches))
            else:
                category = "transport"
                matched = list(set(industry_matches + policy_matches))

            logger.debug(f"匹配成功：分类={category}, 关键词={matched}")
            return True, category, matched

        return False, None, []

    def filter_policies(self, policies: List[Policy]) -> List[Policy]:
        """过滤政策列表

        Args:
            policies: 政策列表

        Returns:
            过滤后的政策列表
        """
        filtered = []

        for policy in policies:
            # 在标题和摘要中匹配
            text = f"{policy.title} {policy.summary or ''}"
            matched, category, keywords = self.match(text)

            if matched:
                policy.category = category
                policy.tags = keywords
                filtered.append(policy)
                logger.info(f"政策匹配：{policy.title[:50]}... [{category}]")

        logger.info(f"过滤完成：{len(filtered)}/{len(policies)} 条政策")
        return filtered


class DuplicateRemover:
    """去重器"""

    def __init__(self):
        self._seen_fingerprints = set()

    def remove(self, policies: List[Policy]) -> List[Policy]:
        """去除重复政策

        Args:
            policies: 政策列表

        Returns:
            去重后的政策列表
        """
        unique = []
        duplicates = 0

        for policy in policies:
            fingerprint = policy.fingerprint
            if fingerprint in self._seen_fingerprints:
                duplicates += 1
                logger.debug(f"重复政策：{policy.title[:50]}...")
            else:
                self._seen_fingerprints.add(fingerprint)
                unique.append(policy)

        logger.info(f"去重完成：{duplicates} 条重复，剩余 {len(unique)} 条")
        return unique
