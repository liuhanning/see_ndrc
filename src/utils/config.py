"""配置加载模块"""
import os
import yaml
from pathlib import Path
from typing import Any, Dict

# LLM 配置
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "dashscope")
DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY", "sk-2a643b19a157474b937c594ed7f0d97c")
DASHSCOPE_MODEL = os.getenv("DASHSCOPE_MODEL", "qwen-plus")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-3.5-turbo")
ZHIPU_API_KEY = os.getenv("ZHIPU_API_KEY", "")
ZHIPU_MODEL = os.getenv("ZHIPU_MODEL", "glm-4-flash")


class Config:
    """配置管理器"""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        self._config_dir = Path(__file__).parent.parent.parent / "config"
        self._config: Dict[str, Any] = {}
        self._secrets: Dict[str, Any] = {}
        self._keywords: Dict[str, Any] = {}
        self._load()
        self._initialized = True

    def _load(self):
        """加载配置文件"""
        # 加载主配置
        config_file = self._config_dir / "config.yaml"
        if not config_file.exists():
            config_file = self._config_dir / "config.example.yaml"

        with open(config_file, "r", encoding="utf-8") as f:
            self._config = yaml.safe_load(f) or {}

        # 加载敏感配置
        secrets_file = self._config_dir / "secrets.yaml"
        if not secrets_file.exists():
            secrets_file = self._config_dir / "secrets.example.yaml"

        with open(secrets_file, "r", encoding="utf-8") as f:
            self._secrets = yaml.safe_load(f) or {}

        # 加载关键词配置
        keywords_file = self._config_dir / "keywords.yaml"
        with open(keywords_file, "r", encoding="utf-8") as f:
            self._keywords = yaml.safe_load(f) or {}

    def reload(self):
        """重新加载配置"""
        self._load()

    def get(self, key: str, default: Any = None) -> Any:
        """获取配置值"""
        keys = key.split(".")
        value = self._config
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            else:
                return default
        return value if value is not None else default

    def get_secret(self, key: str, default: Any = None) -> Any:
        """获取敏感配置值"""
        keys = key.split(".")
        value = self._secrets
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            else:
                return default
        return value if value is not None else default

    @property
    def spider_config(self) -> Dict[str, Any]:
        """获取爬虫配置"""
        return self._config.get("spider", {})

    @property
    def filter_config(self) -> Dict[str, Any]:
        """获取过滤配置"""
        return self._config.get("filter", {})

    @property
    def database_config(self) -> Dict[str, Any]:
        """获取数据库配置"""
        return self._config.get("database", {})

    @property
    def notifier_config(self) -> Dict[str, Any]:
        """获取推送配置"""
        return self._config.get("notifier", {})

    @property
    def keywords(self) -> Dict[str, Any]:
        """获取关键词配置"""
        return self._keywords


# 全局配置实例
config = Config()
