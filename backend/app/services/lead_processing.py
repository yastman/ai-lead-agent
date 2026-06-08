"""LeadProcessingService — orchestrates the full lead pipeline."""

from __future__ import annotations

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

Rules:
- Write all text values in Ukrainian language.
- summary: 1 short sentence, just the business need (no "клієнт хоче", no name). Example: "Автоматизація відділу продажів та прискорення відповідей менеджерів."
- client_need: 3-5 words, the core need.
- recommended_next_step: short action for manager.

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
    ) -> None:
        self._llm = llm_client
        self._sheets = sheets_client
        self._telegram = telegram_notifier
        self._demo_mode = demo_mode

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def process_lead_background(self, lead_id: str, payload: LeadRequest) -> None:
        """Full pipeline (AI + Sheets + Telegram) — runs in background after 202 is sent."""
        created_at = datetime.now(UTC).strftime("%d.%m.%Y %H:%M")
        request_id = str(uuid.uuid4())
        log = logger.bind(lead_id=lead_id, request_id=request_id)

        try:
            normalized = self._normalize(payload)
            classification = await self._classify(normalized)

            import functools

            import anyio
            lead_number = 0
            if self._sheets.spreadsheet_id:
                try:
                    lead_number = await anyio.to_thread.run_sync(self._sheets.get_next_row_number)
                except Exception:
                    pass

            sheets_result: list = [False]
            telegram_result: list = [False]

            async def _run_sheets() -> None:
                r, _ = await anyio.to_thread.run_sync(functools.partial(
                    self._append_to_sheets_sync,
                    lead_id=lead_id, created_at=created_at,
                    normalized=normalized, classification=classification,
                    lead_number=lead_number,
                ))
                sheets_result[0] = r

            async def _run_telegram() -> None:
                r = await anyio.to_thread.run_sync(functools.partial(
                    self._notify_telegram_sync,
                    normalized=normalized, classification=classification,
                    lead_number=lead_number,
                ))
                telegram_result[0] = r

            async with anyio.create_task_group() as tg:
                tg.start_soon(_run_sheets)
                tg.start_soon(_run_telegram)

            log.info("lead_processed_background",
                     lead_type=classification.lead_type,
                     sheets_updated=sheets_result[0],
                     telegram_sent=telegram_result[0])
        except Exception as exc:
            log.error("background_pipeline_failed", error=str(exc))

    async def process_lead(self, payload: LeadRequest) -> LeadResponse:
        lead_id = str(uuid.uuid4())
        request_id = str(uuid.uuid4())
        created_at = datetime.now(UTC).strftime("%d.%m.%Y %H:%M")

        log = logger.bind(lead_id=lead_id, request_id=request_id)
        log.info("lead_received", name=payload.name)

        # 1. Normalize
        normalized = self._normalize(payload)

        # 2. AI classification (with fallback)
        classification = await self._classify(normalized)

        # 3+4. Google Sheets + Telegram in parallel (anyio works with both asyncio and trio)
        import functools

        import anyio
        lead_number = 0
        if self._sheets.spreadsheet_id:
            try:
                lead_number = await anyio.to_thread.run_sync(self._sheets.get_next_row_number)
            except Exception:
                lead_number = 0

        sheets_result: list = [False, 0]
        telegram_result: list = [False]

        async def _run_sheets() -> None:
            r = await anyio.to_thread.run_sync(functools.partial(
                self._append_to_sheets_sync,
                lead_id=lead_id, created_at=created_at,
                normalized=normalized, classification=classification,
                lead_number=lead_number,
            ))
            sheets_result[0], sheets_result[1] = r

        async def _run_telegram() -> None:
            r = await anyio.to_thread.run_sync(functools.partial(
                self._notify_telegram_sync,
                normalized=normalized, classification=classification,
                lead_number=lead_number,
            ))
            telegram_result[0] = r

        async with anyio.create_task_group() as tg:
            tg.start_soon(_run_sheets)
            tg.start_soon(_run_telegram)

        sheets_updated = sheets_result[0]
        telegram_sent = telegram_result[0]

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

        # Write to Sheets only on beforeunload (tab close) — not on every autosave
        if payload.reason == "beforeunload":
            import functools

            import anyio
            created_at = datetime.now(UTC).strftime("%d.%m.%Y %H:%M")

            lead_number = 0
            if self._sheets.spreadsheet_id:
                try:
                    lead_number = await anyio.to_thread.run_sync(self._sheets.get_next_row_number)
                    row = [
                        lead_number,
                        created_at,
                        normalized.get("name", ""),
                        normalized.get("phone", ""),
                        normalized.get("email", ""),
                        normalized.get("company", ""),
                        normalized.get("budget_raw", ""),
                        normalized.get("message", ""),
                        normalized.get("source", ""),
                        normalized.get("utm_source", ""),
                        normalized.get("utm_campaign", ""),
                        "", "", "",  # ai_summary, client_need, urgency
                        fallback_cls.lead_type,
                        "", "",  # classification_reason, recommended_next_step
                        "незавершена",
                    ]
                    await anyio.to_thread.run_sync(functools.partial(self._sheets.append_row, row))
                    log.info("draft_sheets_written", lead_id=lead_id)
                except Exception as exc:
                    log.error("draft_sheets_failed", error=str(exc))

            # Telegram — also non-blocking
            draft_cls = _ClassificationData(
                lead_type=fallback_cls.lead_type,
                summary="", client_need="", urgency="medium",
                classification_reason="", recommended_next_step="",
            )
            await anyio.to_thread.run_sync(functools.partial(
                self._notify_telegram_sync,
                normalized=normalized,
                classification=draft_cls,
                is_draft=True,
                lead_number=lead_number,
            ))

        log.info("draft_processed")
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

    def _append_to_sheets_sync(
        self,
        *,
        lead_id: str,
        created_at: str,
        normalized: dict[str, Any],
        classification: _ClassificationData,
        lead_number: int = 0,
    ) -> tuple[bool, int]:
        """Build the row and append to Google Sheets (blocking, run in threadpool)."""
        row = [
            lead_number,
            created_at,
            normalized.get("name", ""),
            normalized.get("phone", ""),
            normalized.get("email", ""),
            normalized.get("company", ""),
            normalized.get("budget_raw", ""),
            normalized.get("message", ""),
            normalized.get("source", ""),
            normalized.get("utm_source", ""),
            normalized.get("utm_campaign", ""),
            classification.summary,
            classification.client_need,
            classification.urgency,
            classification.lead_type,
            classification.classification_reason,
            classification.recommended_next_step,
            "submitted",
        ]

        if not self._sheets.spreadsheet_id:
            if self._demo_mode:
                logger.info("sheets_skipped_demo_mode", lead_id=lead_id)
                return False, 0
            logger.warning("sheets_not_configured")
            return False, 0

        try:
            self._sheets.append_row(row)
            return True, lead_number
        except Exception as exc:
            logger.error("sheets_append_failed", error=str(exc), lead_id=lead_id)
            return False, lead_number

    # Keep old name as alias for draft path (called directly, not via threadpool)
    def _append_to_sheets(self, *, lead_id: str, created_at: str, normalized: dict[str, Any], classification: _ClassificationData, lead_number: int = 0) -> tuple[bool, int]:
        return self._append_to_sheets_sync(lead_id=lead_id, created_at=created_at, normalized=normalized, classification=classification, lead_number=lead_number)

    def _notify_telegram_sync(
        self,
        *,
        normalized: dict[str, Any],
        classification: _ClassificationData,
        is_draft: bool = False,
        lead_number: int = 0,
    ) -> bool:
        """Send Telegram notification (blocking, run in threadpool)."""
        notification_data = {
            **normalized,
            "summary": classification.summary,
            "urgency": classification.urgency,
            "lead_type": f"{'DRAFT ' if is_draft else ''}{classification.lead_type}",
            "recommended_next_step": classification.recommended_next_step,
            "lead_number": lead_number,
        }
        return self._telegram.send(notification_data)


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
