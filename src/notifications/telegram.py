"""Telegram Bot API notifications for IR alerts."""

import logging
from typing import Optional

import requests

logger = logging.getLogger(__name__)


class TelegramNotifier:
    """Send IR notifications via Telegram Bot API."""

    API_URL = "https://api.telegram.org/bot{token}/{method}"

    def __init__(self, bot_token: str, chat_id: str, enabled: bool = True):
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.enabled = enabled

    def send_alert(
        self,
        message: str,
        severity: str = "info",
        parse_mode: str = "Markdown",
    ) -> bool:
        """Send an alert message to the configured chat."""
        if not self.enabled:
            logger.info("Telegram notifications disabled, skipping")
            return False

        severity_icons = {
            "critical": "🔴",
            "high": "🟠",
            "medium": "🟡",
            "low": "🔵",
            "info": "⚪",
        }
        icon = severity_icons.get(severity, "⚪")
        text = f"{icon} *IR Alert — {severity.upper()}*\n\n{message}"

        return self._send_message(text, parse_mode)

    def send_incident_created(
        self, incident_id: str, playbook: str, severity: str, operator: str
    ) -> bool:
        """Notify about new incident creation."""
        msg = (
            f"🚨 *New Incident Created*\n\n"
            f"*ID:* `{incident_id}`\n"
            f"*Playbook:* {playbook}\n"
            f"*Severity:* {severity.upper()}\n"
            f"*Operator:* {operator}"
        )
        return self.send_alert(msg, severity)

    def send_status_update(
        self, incident_id: str, status: str, details: str = ""
    ) -> bool:
        """Notify about incident status change."""
        msg = (
            f"📋 *Incident Status Update*\n\n"
            f"*ID:* `{incident_id}`\n"
            f"*Status:* {status}"
        )
        if details:
            msg += f"\n*Details:* {details}"
        return self._send_message(msg)

    def send_severity_change(
        self, incident_id: str, old_sev: str, new_sev: str, reason: str = ""
    ) -> bool:
        """Notify about severity escalation."""
        msg = (
            f"⚡ *Severity Change*\n\n"
            f"*ID:* `{incident_id}`\n"
            f"*From:* {old_sev.upper()} → *To:* {new_sev.upper()}"
        )
        if reason:
            msg += f"\n*Reason:* {reason}"
        return self.send_alert(msg, new_sev)

    def _send_message(
        self, text: str, parse_mode: str = "Markdown"
    ) -> bool:
        """Send a message via Telegram Bot API."""
        if not self.enabled or not self.bot_token:
            return False

        url = self.API_URL.format(token=self.bot_token, method="sendMessage")
        payload = {
            "chat_id": self.chat_id,
            "text": text,
            "parse_mode": parse_mode,
        }

        try:
            resp = requests.post(url, json=payload, timeout=10)
            if resp.status_code == 200:
                logger.info("Telegram notification sent")
                return True
            logger.warning(f"Telegram API error: {resp.status_code} {resp.text}")
            return False
        except requests.RequestException as e:
            logger.error(f"Telegram notification failed: {e}")
            return False
