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
        solution_type = data.get("solution_type", "")

        name = _escape(data.get("name", "—"))
        company = _escape(data.get("company", "—"))
        phone = _escape(data.get("phone", "—"))
        email = _escape(data.get("email", "—"))
        summary = _escape(data.get("summary", "—"))
        next_step = _escape(data.get("recommended_next_step", "—"))
        budget = _escape(data.get("budget_raw", ""))

        object_type_raw = data.get("object_type", "")
        object_type_map = {
            "apartment": "Квартира",
            "house": "Будинок",
            "commercial": "Комерція",
        }
        object_type = object_type_map.get(object_type_raw, object_type_raw or "")

        area = data.get("area")
        area_str = f"{area:.0f} м²" if area else ""

        interest = data.get("interest", [])
        interest_map = {
            "smart_home": "Smart Home",
            "electrical": "Електрика",
            "energy_independence": "Енергонезалежність",
            "wireless": "Wireless",
        }
        interest_str = " + ".join(
            interest_map.get(i, i) for i in interest
        ) if interest else ""

        lead_number = data.get("lead_number", 0)
        number_str = f" #{lead_number}" if lead_number else ""
        is_draft = "DRAFT" in lead_type

        # Solution type label
        solution_map = {
            "PROFESSIONAL": "🔥 Professional Smart Home",
            "WIRELESS": "📡 Wireless",
            "CONSULTATION": "💬 Консультація",
        }
        solution_label = solution_map.get(
            solution_type.upper(), solution_type
        ) if solution_type else ""

        header = (
            f"🔔 <b>Незавершена заявка{number_str}</b>"
            if is_draft
            else f"🆕 <b>Заявка Gravity{number_str}</b>"
        )

        msg = f"{header}\n"
        if solution_label:
            msg += f"\n{solution_label}\n"
        msg += f"\n👤 {name}\n"
        msg += f"📞 {phone}\n"
        if email and email != "—":
            msg += f"✉️ {email}\n"
        if object_type or area_str:
            parts = [p for p in [object_type, area_str] if p]
            msg += f"🏠 {' — '.join(parts)}\n"
        if interest_str:
            msg += f"🎯 {interest_str}\n"
        if company and company != "—":
            msg += f"🏢 {company}\n"
        if budget:
            msg += f"💰 {budget}\n"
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
