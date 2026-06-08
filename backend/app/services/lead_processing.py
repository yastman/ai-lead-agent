"""LeadProcessingService — orchestrates the full lead pipeline."""

from __future__ import annotations

import functools
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import anyio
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


def _cell(value: Any) -> Any:
    """Render a value for a Sheets cell (None → empty string)."""
    return "" if value is None else value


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
        """Full pipeline (AI + Sheets + Telegram) — runs in background after 202 is sent.

        Thin wrapper around :meth:`process_lead` that never raises: any failure is
        caught and logged so a background task can't crash the worker.
        """
        try:
            await self.process_lead(payload, lead_id=lead_id)
        except Exception as exc:
            logger.bind(lead_id=lead_id).error("background_pipeline_failed", error=str(exc))

    async def process_lead(
        self, payload: LeadRequest, lead_id: str | None = None
    ) -> LeadResponse:
        """Run the full lead pipeline and return a structured response."""
        lead_id = lead_id or str(uuid.uuid4())
        request_id = str(uuid.uuid4())
        created_at = datetime.now(UTC).strftime("%d.%m.%Y %H:%M")

        log = logger.bind(lead_id=lead_id, request_id=request_id)
        log.info("lead_received", name=payload.name)

        # 1. Normalize
        normalized = self._normalize(payload)

        # 2. AI classification (with deterministic fallback)
        classification = await self._classify(normalized)

        # 3. Sheets + Telegram in parallel
        sheets_updated, telegram_sent = await self._dispatch_io(
            lead_id=lead_id,
            created_at=created_at,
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

        normalized = self._normalize(payload)

        # Minimal deterministic classification for draft
        has_budget = normalized.get("budget_value") is not None
        fallback_cls = classify_lead(
            has_contact=payload.has_contact(),
            has_budget=has_budget,
            message=normalized.get("message", ""),
            name=normalized.get("name", ""),
        )

        # Persist only on beforeunload (tab close) — not on every autosave
        if payload.reason == "beforeunload":
            created_at = datetime.now(UTC).strftime("%d.%m.%Y %H:%M")

            lead_number = 0
            if self._sheets.spreadsheet_id:
                try:
                    lead_number = await anyio.to_thread.run_sync(
                        self._sheets.get_next_row_number
                    )
                    row = self._build_draft_row(
                        lead_number=lead_number,
                        created_at=created_at,
                        normalized=normalized,
                        lead_type=fallback_cls.lead_type,
                    )
                    await anyio.to_thread.run_sync(
                        functools.partial(self._sheets.append_row, row)
                    )
                    log.info("draft_sheets_written", lead_id=lead_id)
                except Exception as exc:
                    log.error("draft_sheets_failed", error=str(exc))

            draft_cls = _ClassificationData(
                lead_type=fallback_cls.lead_type,
                summary="",
                client_need="",
                urgency="medium",
                classification_reason="",
                recommended_next_step="",
            )
            await anyio.to_thread.run_sync(
                functools.partial(
                    self._notify_telegram_sync,
                    normalized=normalized,
                    classification=draft_cls,
                    is_draft=True,
                    lead_number=lead_number,
                )
            )

        log.info("draft_processed")
        return DraftLeadResponse(
            lead_id=lead_id, session_id=session_id, status="draft_saved"
        )

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    async def _dispatch_io(
        self,
        *,
        lead_id: str,
        created_at: str,
        normalized: dict[str, Any],
        classification: _ClassificationData,
    ) -> tuple[bool, bool]:
        """Fetch the lead number, then write to Sheets and Telegram in parallel."""
        lead_number = 0
        if self._sheets.spreadsheet_id:
            try:
                lead_number = await anyio.to_thread.run_sync(
                    self._sheets.get_next_row_number
                )
            except Exception:
                lead_number = 0

        sheets_result = [False]
        telegram_result = [False]

        async def _run_sheets() -> None:
            ok, _ = await anyio.to_thread.run_sync(
                functools.partial(
                    self._append_to_sheets_sync,
                    lead_id=lead_id,
                    created_at=created_at,
                    normalized=normalized,
                    classification=classification,
                    lead_number=lead_number,
                )
            )
            sheets_result[0] = ok

        async def _run_telegram() -> None:
            telegram_result[0] = await anyio.to_thread.run_sync(
                functools.partial(
                    self._notify_telegram_sync,
                    normalized=normalized,
                    classification=classification,
                    lead_number=lead_number,
                )
            )

        async with anyio.create_task_group() as tg:
            tg.start_soon(_run_sheets)
            tg.start_soon(_run_telegram)

        return sheets_result[0], telegram_result[0]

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

    @staticmethod
    def _build_submit_row(
        *,
        lead_number: int,
        created_at: str,
        normalized: dict[str, Any],
        classification: _ClassificationData,
    ) -> list[Any]:
        """Build the 21-column Sheets row for a submitted lead (range Leads!A:U)."""
        return [
            lead_number,
            created_at,
            normalized.get("name", ""),
            normalized.get("phone", ""),
            normalized.get("email", ""),
            normalized.get("company", ""),
            normalized.get("budget_raw", ""),
            _cell(normalized.get("budget_value")),
            normalized.get("budget_currency", ""),
            normalized.get("message", ""),
            normalized.get("source", ""),
            normalized.get("utm_source", ""),
            normalized.get("utm_campaign", ""),
            normalized.get("utm_medium", ""),
            classification.summary,
            classification.client_need,
            classification.urgency,
            classification.lead_type,
            classification.classification_reason,
            classification.recommended_next_step,
            "submitted",
        ]

    @staticmethod
    def _build_draft_row(
        *,
        lead_number: int,
        created_at: str,
        normalized: dict[str, Any],
        lead_type: str,
    ) -> list[Any]:
        """Build the 21-column Sheets row for an abandoned/draft lead."""
        return [
            lead_number,
            created_at,
            normalized.get("name", ""),
            normalized.get("phone", ""),
            normalized.get("email", ""),
            normalized.get("company", ""),
            normalized.get("budget_raw", ""),
            _cell(normalized.get("budget_value")),
            normalized.get("budget_currency", ""),
            normalized.get("message", ""),
            normalized.get("source", ""),
            normalized.get("utm_source", ""),
            normalized.get("utm_campaign", ""),
            normalized.get("utm_medium", ""),
            "",  # ai_summary
            "",  # client_need
            "",  # urgency
            lead_type,
            "",  # classification_reason
            "",  # recommended_next_step
            "незавершена",
        ]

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
        if not self._sheets.spreadsheet_id:
            if self._demo_mode:
                logger.info("sheets_skipped_demo_mode", lead_id=lead_id)
                return False, 0
            logger.warning("sheets_not_configured")
            return False, 0

        row = self._build_submit_row(
            lead_number=lead_number,
            created_at=created_at,
            normalized=normalized,
            classification=classification,
        )
        try:
            self._sheets.append_row(row)
            return True, lead_number
        except Exception as exc:
            logger.error("sheets_append_failed", error=str(exc), lead_id=lead_id)
            return False, lead_number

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


@dataclass(kw_only=True)
class _ClassificationData:
    """Value object returned by :meth:`LeadProcessingService._classify`."""

    summary: str
    client_need: str
    urgency: str
    lead_type: str
    classification_reason: str
    recommended_next_step: str
