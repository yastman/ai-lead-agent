"""LeadProcessingService — orchestrates the full lead pipeline."""

from __future__ import annotations

import time
import uuid
from datetime import UTC, datetime
from typing import Any

import structlog

from backend.app.clients.google_sheets_client import GoogleSheetsClient
from backend.app.clients.litellm_client import LiteLLMClient
from backend.app.clients.telegram_notifier import TelegramNotifier
from backend.app.domain.classifier import (
    build_fallback_summary,
    classify_lead,
)
from backend.app.domain.normalizer import (
    normalize_budget,
    normalize_email,
    normalize_message,
    normalize_name,
    normalize_phone,
    normalize_source,
)
from backend.app.schemas import (
    AIClassification,
    DraftLeadResponse,
    LeadRequest,
    LeadResponse,
)

logger = structlog.get_logger(__name__)

_AI_PROMPT_TEMPLATE = """\
You are a CRM analyst. Analyze the lead below and return a JSON object with exactly these keys:
  summary, client_need, urgency (low|medium|high), lead_type (hot|warm|cold),
  classification_reason, recommended_next_step.

Lead data:
  Name: {name}
  Company: {company}
  Phone: {phone}
  Email: {email}
  Budget: {budget}
  Message: {message}
  Source: {source}

Respond ONLY with a valid JSON object. No markdown, no explanation."""


class LeadProcessingService:
    def __init__(
        self,
        llm_client: LiteLLMClient,
        sheets_client: GoogleSheetsClient,
        telegram_notifier: TelegramNotifier,
        demo_mode: bool = True,
        draft_notify_throttle_seconds: float = 600.0,
    ) -> None:
        self._llm = llm_client
        self._sheets = sheets_client
        self._telegram = telegram_notifier
        self._demo_mode = demo_mode
        # Dedup autosave/beforeunload drafts so we don't spam Telegram on every
        # keystroke-triggered save (one notification per session per window).
        self._draft_throttle = _DraftThrottle(draft_notify_throttle_seconds)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def process_lead(self, payload: LeadRequest) -> LeadResponse:
        lead_id = str(uuid.uuid4())
        request_id = str(uuid.uuid4())
        created_at = datetime.now(UTC).isoformat()

        log = logger.bind(lead_id=lead_id, request_id=request_id)
        log.info("lead_received", name=payload.name)

        # 1. Normalize
        normalized = self._normalize(payload)

        # 2. AI classification (with fallback)
        classification = await self._classify(normalized)

        # 3. Google Sheets
        sheets_updated = await self._append_to_sheets(
            lead_id=lead_id,
            created_at=created_at,
            normalized=normalized,
            classification=classification,
        )

        # 4. Telegram notification
        telegram_sent = await self._notify_telegram(
            normalized=normalized,
            classification=classification,
        )

        log.info(
            "lead_processed",
            lead_type=classification.lead_type,
            sheets_updated=sheets_updated,
            telegram_sent=telegram_sent,
        )

        return LeadResponse(
            lead_id=lead_id,
            request_id=request_id,
            summary=classification.summary,
            client_need=classification.client_need,
            urgency=classification.urgency,
            lead_type=classification.lead_type,
            classification_reason=classification.classification_reason,
            recommended_next_step=classification.recommended_next_step,
            status="submitted",
            sheets_updated=sheets_updated,
            telegram_sent=telegram_sent,
        )

    async def process_draft(self, payload: LeadRequest) -> DraftLeadResponse:
        lead_id = str(uuid.uuid4())
        session_id = (
            payload.session_id.strip()
            if payload.session_id.strip()
            else str(uuid.uuid4())
        )

        log = logger.bind(lead_id=lead_id, session_id=session_id)
        log.info("draft_received", name=payload.name)

        # Normalize
        normalized = self._normalize(payload)

        # Minimal classification for draft
        budget = normalize_budget(payload.budget)
        has_budget = budget.value is not None

        fallback_cls = classify_lead(
            has_contact=payload.has_contact(),
            has_budget=has_budget,
            message=normalized.get("message", ""),
            name=normalized.get("name", ""),
        )

        # Notify Telegram for draft/abandoned leads — but only once per session
        # within the throttle window, so autosave/beforeunload don't spam.
        telegram_sent = False
        if self._draft_throttle.allow(session_id):
            telegram_sent = await self._notify_telegram(
                normalized=normalized,
                classification=_ClassificationData(
                    lead_type=fallback_cls.lead_type,
                    summary=build_fallback_summary(
                        normalized.get("name", ""),
                        normalized.get("message", ""),
                        fallback_cls.lead_type,
                    ),
                    client_need="",
                    urgency="medium",
                    classification_reason=fallback_cls.classification_reason,
                    recommended_next_step=fallback_cls.recommended_next_step,
                ),
                is_draft=True,
            )
        else:
            log.info("draft_telegram_throttled", session_id=session_id)

        log.info("draft_processed", telegram_sent=telegram_sent)
        return DraftLeadResponse(
            lead_id=lead_id, session_id=session_id, status="draft_saved"
        )

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _normalize(self, payload: LeadRequest) -> dict[str, Any]:
        budget = normalize_budget(payload.budget)
        return {
            "name": normalize_name(payload.name),
            "phone": normalize_phone(payload.phone),
            "email": normalize_email(payload.email),
            "company": normalize_name(payload.company),
            "budget_raw": budget.raw,
            "budget_value": budget.value,
            "budget_currency": budget.currency,
            "message": normalize_message(payload.message),
            "source": normalize_source(payload.source),
            "utm_source": payload.utm_source.strip(),
            "utm_campaign": payload.utm_campaign.strip(),
            "utm_medium": payload.utm_medium.strip(),
            "contact_method": payload.contact_method,
            "request_purpose": payload.request_purpose,
        }

    async def _classify(self, normalized: dict[str, Any]) -> _ClassificationData:
        """Try AI classification first; fall back to deterministic rules."""
        has_budget = normalized.get("budget_value") is not None
        has_contact = bool(normalized.get("phone") or normalized.get("email"))

        # --- AI attempt ---
        prompt = _AI_PROMPT_TEMPLATE.format(
            name=normalized.get("name", ""),
            company=normalized.get("company", ""),
            phone=normalized.get("phone", ""),
            email=normalized.get("email", ""),
            budget=normalized.get("budget_raw", ""),
            message=normalized.get("message", ""),
            source=normalized.get("source", ""),
        )
        raw = await self._llm.complete([{"role": "user", "content": prompt}])

        if raw is not None:
            try:
                ai = AIClassification.model_validate(raw)
                # Sanity check: downgrade HOT to WARM if no contact
                lead_type = ai.lead_type
                if lead_type == "hot" and not has_contact:
                    lead_type = "warm"
                logger.info("ai_classification_used", lead_type=lead_type)
                return _ClassificationData(
                    summary=ai.summary,
                    client_need=ai.client_need,
                    urgency=ai.urgency,
                    lead_type=lead_type,
                    classification_reason=ai.classification_reason,
                    recommended_next_step=ai.recommended_next_step,
                )
            except Exception as exc:
                logger.warning("ai_classification_invalid", error=str(exc))

        # --- Deterministic fallback ---
        logger.info("deterministic_fallback_used")
        fallback = classify_lead(
            has_contact=has_contact,
            has_budget=has_budget,
            message=normalized.get("message", ""),
            name=normalized.get("name", ""),
        )
        summary = build_fallback_summary(
            normalized.get("name", ""),
            normalized.get("message", ""),
            fallback.lead_type,
        )
        return _ClassificationData(
            summary=summary,
            client_need=normalized.get("message", "")[:100],
            urgency="medium",
            lead_type=fallback.lead_type,
            classification_reason=fallback.classification_reason,
            recommended_next_step=fallback.recommended_next_step,
        )

    async def _append_to_sheets(
        self,
        *,
        lead_id: str,
        created_at: str,
        normalized: dict[str, Any],
        classification: _ClassificationData,
    ) -> bool:
        """Build the 19-column row and append to Google Sheets."""
        # Column order per TZ section 10 (A-S):
        row = [
            created_at,  # A  created_at
            normalized.get("name", ""),  # B  name
            normalized.get("phone", ""),  # C  phone
            normalized.get("email", ""),  # D  email
            normalized.get("company", ""),  # E  company
            normalized.get("budget_raw", ""),  # F  budget_raw
            str(normalized.get("budget_value") or ""),  # G  budget_value
            normalized.get("budget_currency", ""),  # H  budget_currency
            normalized.get("message", ""),  # I  message
            normalized.get("source", ""),  # J  source
            normalized.get("utm_source", ""),  # K  utm_source
            normalized.get("utm_campaign", ""),  # L  utm_campaign
            classification.summary,  # M  ai_summary
            classification.client_need,  # N  client_need
            classification.urgency,  # O  urgency
            classification.lead_type,  # P  lead_type
            classification.classification_reason,  # Q  classification_reason
            classification.recommended_next_step,  # R  recommended_next_step
            "submitted",  # S  status
        ]

        if not self._sheets.spreadsheet_id:
            if self._demo_mode:
                logger.info("sheets_skipped_demo_mode", lead_id=lead_id)
                return False
            logger.warning("sheets_not_configured")
            return False

        try:
            await self._sheets.append_row(row)
            return True
        except Exception as exc:
            logger.error("sheets_append_failed", error=str(exc), lead_id=lead_id)
            return False

    async def _notify_telegram(
        self,
        *,
        normalized: dict[str, Any],
        classification: _ClassificationData,
        is_draft: bool = False,
    ) -> bool:
        """Send Telegram notification. Never raises; failure is logged."""
        notification_data = {
            **normalized,
            "summary": classification.summary,
            "urgency": classification.urgency,
            "lead_type": f"{'DRAFT ' if is_draft else ''}{classification.lead_type}",
            "recommended_next_step": classification.recommended_next_step,
        }
        return await self._telegram.send(notification_data)


class _ClassificationData:
    """Simple value object returned by _classify()."""

    def __init__(
        self,
        *,
        summary: str,
        client_need: str,
        urgency: str,
        lead_type: str,
        classification_reason: str,
        recommended_next_step: str,
    ) -> None:
        self.summary = summary
        self.client_need = client_need
        self.urgency = urgency
        self.lead_type = lead_type
        self.classification_reason = classification_reason
        self.recommended_next_step = recommended_next_step


class _DraftThrottle:
    """In-memory per-session throttle for draft Telegram notifications.

    Drafts are saved on every autosave tick and on ``beforeunload``; without
    throttling that would fire a Telegram message per keystroke-batch. This
    keeps a single notification per session within ``ttl_seconds``.

    Single-process / in-memory by design (MVP monolith). A TTL value of ``0``
    (or negative) disables throttling entirely.
    """

    def __init__(self, ttl_seconds: float) -> None:
        self._ttl = ttl_seconds
        self._last_sent: dict[str, float] = {}

    def allow(self, key: str, *, now: float | None = None) -> bool:
        """Return True if a notification may be sent for ``key`` right now."""
        if self._ttl <= 0:
            return True
        current = time.monotonic() if now is None else now
        # Purge expired entries to keep the map bounded.
        self._last_sent = {
            k: ts for k, ts in self._last_sent.items() if current - ts < self._ttl
        }
        last = self._last_sent.get(key)
        if last is not None and (current - last) < self._ttl:
            return False
        self._last_sent[key] = current
        return True
