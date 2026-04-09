"""测试脚本"""
import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.utils.config import config
from src.utils.logger import logger, setup_logger
from src.pipeline.filter import KeywordFilter, DuplicateRemover
from src.pipeline.models import Policy
from src.pipeline.storage import PolicyDatabase
from src.notifier.feishu import FeishuNotifier


def test_config():
    """测试配置加载"""
    print("=" * 40)
    print("测试配置加载")
    print("=" * 40)

    print(f"爬虫配置：{config.spider_config}")
    print(f"推送配置：{config.notifier_config}")
    print(f"关键词数量：交通 {len(config.keywords.get('transport', {}).get('level1', []))}")
    print("[OK] 配置加载成功\n")


def test_filter():
    """测试关键词过滤"""
    print("=" * 40)
    print("测试关键词过滤")
    print("=" * 40)

    filter = KeywordFilter()

    test_cases = [
        ("交通运输部关于推进交通强国建设的指导意见", True, "transport"),
        ("发改委关于印发低空经济发展规划的通知", True, "low_altitude"),
        ("财政部关于 2024 年预算安排的通知", False, None),
        ("教育部关于做好 2024 年工作的通知", False, None),
    ]

    for text, expected_match, expected_category in test_cases:
        matched, category, keywords = filter.match(text)
        status = "[OK]" if matched == expected_match else "[FAIL]"
        print(f'{status} "{text}"')
        print(f"   匹配：{matched}, 分类：{category}, 关键词：{keywords}")

    print()


def test_database():
    """测试数据库"""
    print("=" * 40)
    print("测试数据库")
    print("=" * 40)

    db = PolicyDatabase()

    # 测试保存
    policy = Policy(
        title="测试政策",
        source="测试来源",
        publish_date="2024-01-01",
        url="https://example.com/test",
        site="test",
        level="local"
    )

    success = db.save(policy)
    print(f"[{'OK' if success else 'FAIL'}] 保存政策")

    # 测试查询
    policies = db.get_recent_policies(days=1)
    print(f"[{'OK' if policies else 'FAIL'}] 查询政策，共 {len(policies)} 条\n")


def test_feishu():
    """测试飞书推送"""
    print("=" * 40)
    print("测试飞书推送")
    print("=" * 40)

    notifier = FeishuNotifier()

    if not notifier.webhook_url or "YOUR_WEBHOOK" in notifier.webhook_url:
        print("[WARN] 飞书 Webhook 未配置，跳过测试\n")
        return

    success = notifier.send_test_message()
    print(f"[{'OK' if success else 'FAIL'}] 发送测试消息\n")


def main():
    """运行所有测试"""
    print("\n")
    print("╔" + "═" * 58 + "╗")
    print("║" + " " * 15 + "政策监控系统 - 测试套件" + " " * 15 + "║")
    print("╚" + "═" * 58 + "╝")
    print("\n")

    test_config()
    test_filter()
    test_database()
    test_feishu()

    print("=" * 40)
    print("测试完成")
    print("=" * 40)


if __name__ == "__main__":
    main()
