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
        # Reused across requests for connection pooling. HTTPX recommends a
        # single long-lived client over per-request instances. Created lazily
        # so the object can be built outside a running event loop.
        self._client: httpx.AsyncClient | None = None

    def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(timeout=self.timeout)
        return self._client

    async def aclose(self) -> None:
        """Close the pooled HTTP client. Call on application shutdown."""
        if self._client is not None and not self._client.is_closed:
            await self._client.aclose()
        self._client = None

    def _build_message(self, data: dict) -> str:
        lead_type = data.get("lead_type", "").upper()
        urgency = data.get("urgency", "").upper()
        budget_raw = _escape(data.get("budget_raw", "—"))
        name = _escape(data.get("name", "—"))
        company = _escape(data.get("company", "—"))
        phone = _escape(data.get("phone", "—"))
        email = _escape(data.get("email", "—"))
        summary = _escape(data.get("summary", "—"))
        next_step = _escape(data.get("recommended_next_step", "—"))
        source = _escape(data.get("source", "—"))
        utm_source = _escape(data.get("utm_source", "—"))
        utm_campaign = _escape(data.get("utm_campaign", "—"))

        type_icon = {"HOT": "🔥", "WARM": "🌤", "COLD": "❄️"}.get(lead_type, "📋")

        return (
            f"🆕 <b>Нова заявка</b>\n\n"
            f"{type_icon} Lead: <b>{_escape(lead_type)}</b>\n"
            f"⏱ Urgency: <b>{_escape(urgency)}</b>\n"
            f"💰 Budget: {budget_raw}\n\n"
            f"👤 {name}\n"
            f"🏢 {company}\n"
            f"📞 {phone}\n"
            f"✉️ {email}\n\n"
            f"🧠 <b>Summary:</b>\n{summary}\n\n"
            f"✅ <b>Next step:</b>\n{next_step}\n\n"
            f"📍 <b>Source:</b>\n{source} | {utm_source} | {utm_campaign}"
        )

    async def send(self, data: dict) -> bool:
        """Send notification. Returns True on success, False on failure (non-blocking).

        Uses a reused ``httpx.AsyncClient`` so the FastAPI event loop is not
        blocked and connections are pooled across requests.
        """
        if not self.bot_token or not self.chat_id:
            logger.warning("telegram_not_configured")
            return False

        text = self._build_message(data)
        # Telegram max text length is 4096 chars
        if len(text) > 4096:
            text = text[:4090] + "\n…"

        url = _BASE_URL.format(token=self.bot_token)
        try:
            client = self._get_client()
            response = await client.post(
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
