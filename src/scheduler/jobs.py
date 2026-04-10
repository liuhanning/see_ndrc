"""定时任务调度器"""
from datetime import datetime
from typing import List

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.events import EVENT_JOB_ERROR, EVENT_JOB_EXECUTED

from ..utils.config import config
from ..utils.logger import logger
from ..spiders.ndrc import NDRCSpider
from ..spiders.guizhou import GuizhouSpider
from ..pipeline.filter import KeywordFilter, DuplicateRemover
from ..pipeline.storage import PolicyDatabase
from ..pipeline.analyzer import analyzer
from ..notifier.feishu import FeishuNotifier


class PolicyScheduler:
    """政策爬虫调度器"""

    def __init__(self):
        self.scheduler_config = config.get("scheduler", {})
        self.enabled = self.scheduler_config.get("enabled", True)
        # 默认改为每天晚上执行
        self.crawl_times = self.scheduler_config.get("crawl_times", ["20:00", "21:00", "22:00"])

        # 初始化多个爬虫，每个爬虫独立调度
        self.spider_configs = [
            {"name": "ndrc", "spider": NDRCSpider(), "time_offset": 0},      # 20:00
            {"name": "guizhou", "spider": GuizhouSpider(), "time_offset": 60}, # 21:00
        ]
        self.filter = KeywordFilter()
        self.dedup = DuplicateRemover()
        self.db = PolicyDatabase()
        self.notifier = FeishuNotifier()

        # 调度器
        self.scheduler = BackgroundScheduler()

        # 注册事件监听
        self.scheduler.add_listener(self._on_job_executed, EVENT_JOB_EXECUTED)
        self.scheduler.add_listener(self._on_job_error, EVENT_JOB_ERROR)

        logger.info(f"调度器初始化完成，定时任务：{self.crawl_times}")

    def _on_job_executed(self, event):
        """任务执行成功回调"""
        logger.info(f"任务执行成功：{event.job_id}")

    def _on_job_error(self, event):
        """任务执行失败回调"""
        logger.error(f"任务执行失败：{event.job_id}, 异常：{event.exception}")

    def crawl_job(self, spider_config=None):
        """爬取任务

        Args:
            spider_config: 爬虫配置，如果为 None 则执行所有爬虫
        """
        logger.info("=" * 50)
        logger.info("开始执行爬取任务")
        logger.info("=" * 50)

        try:
            # 检查是否在工作时间（晚上也允许爬取）
            hour = datetime.now().hour
            # 放宽时间限制，允许晚上爬取（6:00-23:00）
            work_hours = config.get("spider.work_hours", [6, 23])
            if hour < work_hours[0] or hour > work_hours[1]:
                logger.warning(f"当前时间 {hour} 点不在工作时间 {work_hours} 范围内，跳过")
                return

            # 执行爬虫
            all_policies = []

            if spider_config:
                # 执行单个爬虫
                spiders_to_run = [spider_config]
            else:
                # 执行所有爬虫
                spiders_to_run = self.spider_configs

            for spider_cfg in spiders_to_run:
                spider = spider_cfg["spider"]
                logger.info(f"爬取 {spider.name} ({spider.base_url})")
                try:
                    policies = spider.crawl(max_pages=3)
                    logger.info(f"{spider.name} 爬取到 {len(policies)} 条政策")
                    all_policies.extend(policies)
                except Exception as e:
                    logger.error(f"{spider.name} 爬取失败：{e}")

            logger.info(f"总计爬取到 {len(all_policies)} 条政策")

            if not all_policies:
                logger.info("无新政策")
                return

            # 关键词过滤
            filtered = self.filter.filter_policies(all_policies)
            logger.info(f"过滤后剩余 {len(filtered)} 条政策")

            if not filtered:
                logger.info("无匹配关键词的政策")
                return

            # 去重
            unique = self.dedup.remove(filtered)
            logger.info(f"去重后剩余 {len(unique)} 条政策")

            if not unique:
                logger.info("无新政策（均已存在）")
                return

            # 大模型分析
            logger.info("开始大模型分析...")
            analyzed_policies = []
            for policy in unique:
                try:
                    analyzed_policy = analyzer.analyze_policy(policy)
                    analyzed_policies.append(analyzed_policy)
                except Exception as e:
                    logger.error(f"分析政策失败 {policy.title}: {e}")
                    analyzed_policies.append(policy)
            logger.info(f"大模型分析完成：{len(analyzed_policies)} 条")

            # 保存到数据库
            self.db.save_batch(analyzed_policies)

            # 飞书推送
            if config.get("notifier.enabled", True):
                today = datetime.now().strftime("%Y-%m-%d")
                self.notifier.send_daily_report(analyzed_policies, today)

            logger.info("爬取任务完成")

        except Exception as e:
            logger.exception(f"爬取任务异常：{e}")
            raise

    def start(self):
        """启动调度器"""
        # 为每个爬虫添加独立的定时任务，分散执行时间
        for i, spider_cfg in enumerate(self.spider_configs):
            # 使用不同的时间点，分散负载
            if i < len(self.crawl_times):
                time_str = self.crawl_times[i]
            else:
                # 如果爬虫数量多于时间配置，默认使用 22:00
                time_str = "22:00"

            hour, minute = map(int, time_str.split(":"))

            # 创建带参数的任务
            self.scheduler.add_job(
                self.crawl_job,
                CronTrigger(hour=hour, minute=minute),
                id=f"crawl_{spider_cfg['name']}_{time_str}",
                name=f"爬取任务-{spider_cfg['name']}-{time_str}",
                kwargs={"spider_config": spider_cfg}
            )
            logger.info(f"添加定时任务：{spider_cfg['name']} - {time_str}")

        # 启动
        logger.info("启动调度器...")
        self.scheduler.start()

    def run_once(self):
        """立即执行一次爬取"""
        logger.info("执行单次爬取任务")
        self.crawl_job()


def main():
    """主入口"""
    import sys

    scheduler = PolicyScheduler()

    if len(sys.argv) > 1 and sys.argv[1] == "--once":
        # 单次运行
        scheduler.run_once()
    else:
        # 定时运行
        scheduler.start()


if __name__ == "__main__":
    main()
