"""日志配置模块"""
import logging
import sys
from pathlib import Path
from logging.handlers import RotatingFileHandler, TimedRotatingFileHandler

from .config import config


def setup_logger(name: str = "policy_monitor") -> logging.Logger:
    """设置日志记录器

    Args:
        name: 日志记录器名称

    Returns:
        配置好的日志记录器
    """
    logger = logging.getLogger(name)

    # 如果已有处理器，不重复设置
    if logger.handlers:
        return logger

    logger.setLevel(getattr(logging, config.get("logging.level", "INFO")))

    # 创建 formatter
    formatter = logging.Formatter(
        config.get("logging.format", "%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    )

    # 控制台处理器
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # 文件处理器 - 按时间轮转
    log_file = Path(config.get("logging.file", "logs/policy_monitor.log"))
    log_file.parent.mkdir(parents=True, exist_ok=True)

    file_handler = TimedRotatingFileHandler(
        log_file,
        when="D",  # 按天轮转
        interval=1,
        backupCount=config.get("logging.retention_days", 180),
        encoding="utf-8"
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger


# 全局日志记录器
logger = setup_logger()
