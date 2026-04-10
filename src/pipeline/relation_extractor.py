"""政策关联关系提取器"""
import re
from typing import List, Dict, Optional
from ..utils.logger import logger


class PolicyRelationExtractor:
    """从政策内容中提取引用关系"""
    
    # 常见引用模式
    REFERENCE_PATTERNS = [
        # "根据《XXX》"
        r'根据\s*《([^》]+)》',
        # "落实 XXX 精神"
        r'落实\s+([^\s,，.。]+)\s*精神',
        # "按照 XXX 要求"
        r'按照\s+([^\s,，.。]+)\s*要求',
        # "贯彻 XXX 部署"
        r'贯彻\s+([^\s,，.。]+)\s*部署',
        # "XXX 号文件"
        r'([^\s,，.。]+)\s*号文件',
        # "国发〔2026〕X 号"
        r'(国发〔\d+〕\d+ 号)',
        # "发改 XXX〔2026〕X 号"
        r'(发改 [^\s,，.。]+〔\d+〕\d+ 号)',
    ]
    
    # 关系类型
    RELATION_TYPES = {
        '根据': 'based_on',      # 基于某政策
        '落实': 'implement',     # 落实某政策
        '按照': 'according_to',  # 按照某要求
        '贯彻': 'carry_out',     # 贯彻某部署
        '号': 'document_ref',    # 文件引用
    }
    
    def __init__(self):
        self.compiled_patterns = [
            (pattern, relation_type) 
            for pattern, relation_type in zip(
                self.REFERENCE_PATTERNS,
                list(self.RELATION_TYPES.values())
            )
        ]
    
    def extract_relations(self, content: str, title: str = "") -> List[Dict]:
        """从政策内容中提取关联关系
        
        Args:
            content: 政策全文内容
            title: 政策标题（也用于提取）
            
        Returns:
            关联政策列表 [{'relation': str, 'reference': str}, ...]
        """
        relations = []
        text = f"{title} {content}"
        
        for pattern, relation_type in self.compiled_patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                if match and len(match) > 1:  # 过滤太短的匹配
                    relations.append({
                        'relation': relation_type,
                        'reference': match.strip()
                    })
        
        # 去重
        seen = set()
        unique_relations = []
        for rel in relations:
            key = f"{rel['relation']}:{rel['reference']}"
            if key not in seen:
                seen.add(key)
                unique_relations.append(rel)
        
        logger.debug(f"提取到 {len(unique_relations)} 条关联关系")
        return unique_relations
    
    def build_policy_chain(self, relations: List[Dict]) -> str:
        """构建政策链条描述
        
        Args:
            relations: 关联关系列表
            
        Returns:
            政策链条描述字符串
        """
        if not relations:
            return ""
        
        # 分类关系
        based_on = [r['reference'] for r in relations if r['relation'] == 'based_on']
        implement = [r['reference'] for r in relations if r['relation'] == 'implement']
        
        parts = []
        if based_on:
            parts.append(f"上位政策：{', '.join(based_on[:3])}")  # 最多显示 3 个
        if implement:
            parts.append(f"落实：{', '.join(implement[:3])}")
        
        return ' → '.join(parts) if parts else ""
    
    def extract_policy_id(self, reference: str) -> Optional[int]:
        """尝试从引用中提取政策 ID（需要数据库支持）
        
        Args:
            reference: 引用文本
            
        Returns:
            政策 ID（如果匹配到）
        """
        # 这里可以扩展为数据库查询
        # 目前返回 None，留给后续实现
        return None


def extract_relations_from_policy(policy) -> dict:
    """便捷函数：从 Policy 对象提取关联信息
    
    Args:
        policy: Policy 对象
        
    Returns:
        {'related_policies': [...], 'policy_chain': str}
    """
    extractor = PolicyRelationExtractor()
    
    content = policy.content or ""
    summary = policy.summary or ""
    
    # 从内容和摘要中提取
    relations = extractor.extract_relations(content, policy.title)
    
    # 构建政策链条
    policy_chain = extractor.build_policy_chain(relations)
    
    return {
        'related_policies': relations,
        'policy_chain': policy_chain
    }
