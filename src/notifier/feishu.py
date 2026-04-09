"""飞书推送模块"""
import hashlib
import hmac
import base64
import time
from typing import List

import requests

from ..utils.config import config
from ..utils.logger import logger
from ..pipeline.models import Policy


class FeishuNotifier:
    """飞书机器人通知"""

    def __init__(self):
        notifier_config = config.notifier_config
        self.enabled = notifier_config.get("enabled", True)
        self.webhook_url = config.get_secret("feishu.webhook_url", "")
        self.secret = config.get_secret("feishu.secret", "")

        if not self.webhook_url:
            logger.warning("飞书 Webhook URL 未配置，推送将跳过")

        logger.info(f"飞书推送初始化：enabled={self.enabled}")

    def _generate_sign(self, timestamp: str) -> str:
        """生成飞书加签"""
        if not self.secret:
            return ""

        string_to_sign = f"{timestamp}\n{self.secret}"
        hmac_code = hmac.new(
            string_to_sign.encode("utf-8"),
            digestmod=hashlib.sha256
        ).digest()
        sign = base64.b64encode(hmac_code).decode("utf-8")
        return sign

    def _send(self, content: dict) -> bool:
        """发送消息

        Args:
            content: 消息内容

        Returns:
            是否发送成功
        """
        if not self.webhook_url:
            logger.warning("飞书 Webhook 未配置，跳过发送")
            return False

        # 添加时间戳和签名
        timestamp = str(int(time.time()))
        headers = {"Content-Type": "application/json"}

        if self.secret:
            sign = self._generate_sign(timestamp)
            url = f"{self.webhook_url}?timestamp={timestamp}&sign={sign}"
        else:
            url = self.webhook_url

        try:
            response = requests.post(url, json=content, headers=headers, timeout=10)
            result = response.json()

            if result.get("code") == 0:
                logger.info("飞书推送成功")
                return True
            else:
                logger.error(f"飞书推送失败：{result}")
                return False

        except Exception as e:
            logger.error(f"飞书推送异常：{e}")
            return False

    def send_daily_report(self, policies: List[Policy], date: str) -> bool:
        """发送每日政策日报

        Args:
            policies: 政策列表
            date: 日期字符串 YYYY-MM-DD

        Returns:
            是否发送成功
        """
        if not policies:
            logger.info("今日无新政策，跳过推送")
            return True

        # 按级别分组
        national = [p for p in policies if p.level == "national"]
        provincial = [p for p in policies if p.level == "provincial"]
        city = [p for p in policies if p.level == "local"]

        # 构建消息内容
        content_lines = [f"【政策日报】{date}\n"]
        content_lines.append("━" * 35)

        if national:
            content_lines.append(f"\n🔴 国家级 ({len(national)} 条)")
            content_lines.append("─" * 33)
            for i, p in enumerate(national, 1):
                content_lines.append(f"{i}. {p.title}")
                if p.doc_number:
                    content_lines.append(f"   文号：{p.doc_number}")
                content_lines.append(f"   链接：{p.url}\n")

        if provincial:
            content_lines.append(f"\n🟡 省级 ({len(provincial)} 条)")
            content_lines.append("─" * 33)
            for i, p in enumerate(provincial, 1):
                content_lines.append(f"{i}. {p.title}")
                content_lines.append(f"   来源：{p.source}")
                content_lines.append(f"   链接：{p.url}\n")

        if city:
            content_lines.append(f"\n🟢 市级 ({len(city)} 条)")
            content_lines.append("─" * 33)
            for i, p in enumerate(city, 1):
                content_lines.append(f"{i}. {p.title}")
                content_lines.append(f"   来源：{p.source}")
                content_lines.append(f"   链接：{p.url}\n")

        content_lines.append("\n" + "━" * 35)
        content_lines.append(f"共 {len(policies)} 条")

        # 飞书文本消息
        content = {
            "msg_type": "text",
            "content": {
                "text": "\n".join(content_lines)
            }
        }

        return self._send(content)

    def send_test_message(self) -> bool:
        """发送测试消息"""
        content = {
            "msg_type": "text",
            "content": {
                "text": "【测试】政策监控系统已启动\n" +
                        f"时间：{time.strftime('%Y-%m-%d %H:%M:%S')}"
            }
        }
        return self._send(content)
