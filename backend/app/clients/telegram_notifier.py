"""Telegram notification adapter — sends a structured HTML message."""

from __future__ import annotations

import html

import httpx
import structlog

logger = structlog.get_logger(__name__)

_BASE_URL = "https://api.telegram.org/bot{token}/sendMessage"


def _escape(text: str) -> str:
    """Escape HTML special chars for Telegram parse_mode=HTML."""
    return html.escape(str(text))


class TelegramNotifier:
    def __init__(self, bot_token: str, chat_id: str, timeout: int = 15) -> None:
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.timeout = timeout

    def _build_message(self, data: dict) -> str:
        lead_type = data.get("lead_type", "").upper()
        urgency = data.get("urgency", "").upper()
        _escape(data.get("budget_raw", "—"))
        name = _escape(data.get("name", "—"))
        company = _escape(data.get("company", "—"))
        phone = _escape(data.get("phone", "—"))
        email = _escape(data.get("email", "—"))
        summary = _escape(data.get("summary", "—"))
        next_step = _escape(data.get("recommended_next_step", "—"))
        _escape(data.get("source", "—"))
        _escape(data.get("utm_source", "—"))
        _escape(data.get("utm_campaign", "—"))

        lead_number = data.get("lead_number", 0)
        number_str = f" #{lead_number}" if lead_number else ""
        is_draft = "DRAFT" in lead_type

        type_icon = {"HOT": "🔥", "WARM": "🌤", "COLD": "❄️"}.get(lead_type.replace("DRAFT ", ""), "📋")
        type_ua = {"HOT": "ГАРЯЧИЙ", "WARM": "ТЕПЛИЙ", "COLD": "ХОЛОДНИЙ"}.get(lead_type.replace("DRAFT ", ""), lead_type)
        {"LOW": "НИЗЬКА", "MEDIUM": "СЕРЕДНЯ", "HIGH": "ВИСОКА"}.get(urgency, urgency)

        header = f"🔔 <b>Незавершена заявка{number_str}</b> — {type_icon} {type_ua}" if is_draft else f"🆕 <b>Заявка{number_str}</b> — {type_icon} {type_ua}"

        msg = (
            f"{header}\n\n"
            f"👤 {name}\n"
            f"📞 {phone}\n"
            f"✉️ {email}\n"
        )
        if company and company != "—":
            msg += f"🏢 {company}\n"
        if summary and summary != "—":
            msg += f"\n💬 {summary}\n"
        if next_step and next_step != "—" and not is_draft:
            msg += f"\n✅ {next_step}"
        return msg

    def send(self, data: dict) -> bool:
        """Send notification. Returns True on success, False on failure (non-blocking)."""
        if not self.bot_token or not self.chat_id:
            logger.warning("telegram_not_configured")
            return False

        text = self._build_message(data)
        # Telegram max text length is 4096 chars
        if len(text) > 4096:
            text = text[:4090] + "\n…"

        url = _BASE_URL.format(token=self.bot_token)
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(
                    url,
                    json={"chat_id": self.chat_id, "text": text, "parse_mode": "HTML"},
                )

            body = response.json()
            if not response.is_success or not body.get("ok"):
                logger.warning(
                    "telegram_send_failed",
                    status=response.status_code,
                    description=body.get("description"),
                )
                return False

            logger.info("telegram_sent_ok")
            return True
        except Exception as exc:
            logger.warning("telegram_send_error", error=str(exc))
            return False
