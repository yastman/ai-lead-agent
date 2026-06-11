"""TDD tests for draft lead → Sheets behavior.

Rules:
- reason="beforeunload"  → writes to Sheets with status "незавершена"
- reason="autosave"      → does NOT write to Sheets
- reason=""              → does NOT write to Sheets
"""

from __future__ import annotations

import pytest

from backend.app.schemas import LeadRequest
from backend.app.services.lead_processing import LeadProcessingService


def _draft_payload(reason: str) -> LeadRequest:
    return LeadRequest(
        name="Ярослав",
        phone="+380991234567",
        email="test@test.com",
        message="хочу автоматизацію",
        session_id="sess-draft",
        reason=reason,
    )


@pytest.mark.anyio()
async def test_beforeunload_draft_writes_to_sheets(
    lead_service: LeadProcessingService,
    fake_sheets,
) -> None:
    """beforeunload → one row appended to Sheets with status 'незавершена'."""
    result = await lead_service.process_draft(_draft_payload("beforeunload"))

    assert len(fake_sheets.appended_rows) == 1
    row = fake_sheets.appended_rows[0]
    assert len(row) == 11  # 11 columns per TZ
    # Column 9 is Статус
    assert row[9] == "незавершена"
    assert result.status == "draft_saved"


@pytest.mark.anyio()
async def test_autosave_draft_does_not_write_to_sheets(
    lead_service: LeadProcessingService,
    fake_sheets,
) -> None:
    """autosave → Sheets must NOT be touched."""
    await lead_service.process_draft(_draft_payload("autosave"))

    assert len(fake_sheets.appended_rows) == 0


@pytest.mark.anyio()
async def test_empty_reason_draft_does_not_write_to_sheets(
    lead_service: LeadProcessingService,
    fake_sheets,
) -> None:
    """No reason → Sheets must NOT be touched."""
    await lead_service.process_draft(_draft_payload(""))

    assert len(fake_sheets.appended_rows) == 0


@pytest.mark.anyio()
async def test_beforeunload_draft_sends_telegram(
    lead_service: LeadProcessingService,
    fake_telegram,
) -> None:
    """beforeunload draft MUST send Telegram with '🔔 Незавершена заявка' marker."""
    await lead_service.process_draft(_draft_payload("beforeunload"))

    assert len(fake_telegram.sent_messages) == 1
    msg = fake_telegram.sent_messages[0]
    assert "незавершена" in msg.lower() or "abandoned" in msg.lower() or "🔔" in msg


@pytest.mark.anyio()
async def test_autosave_draft_does_not_send_telegram(
    lead_service: LeadProcessingService,
    fake_telegram,
) -> None:
    """autosave must NOT send Telegram."""
    await lead_service.process_draft(_draft_payload("autosave"))

    assert len(fake_telegram.sent_messages) == 0
