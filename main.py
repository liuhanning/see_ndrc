"""主运行脚本"""
import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

from src.scheduler.jobs import PolicyScheduler
from src.utils.logger import logger


def main():
    """主函数"""
    logger.info("=" * 60)
    logger.info("政策实时监控系统 - MVP")
    logger.info("=" * 60)

    scheduler = PolicyScheduler()

    if len(sys.argv) > 1 and sys.argv[1] == "--once":
        # 单次运行模式
        logger.info("单次运行模式")
        scheduler.run_once()
    else:
        # 定时调度模式
        logger.info("定时调度模式")
        scheduler.start()


if __name__ == "__main__":
    main()
