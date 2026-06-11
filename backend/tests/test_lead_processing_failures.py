"""Tests for failure/fallback paths in LeadProcessingService."""

from __future__ import annotations

import pytest

from backend.app.schemas import LeadRequest
from backend.app.services.lead_processing import LeadProcessingService


@pytest.fixture()
def payload() -> LeadRequest:
    return LeadRequest(
        name="Test User",
        phone="+359888123456",
        email="test@example.com",
        message="Need help with automation tooling integration",
        budget="2000 EUR",
        session_id="sess-fail",
    )


@pytest.mark.anyio()
async def test_ai_unavailable_uses_deterministic_fallback(
    lead_service: LeadProcessingService,
    payload: LeadRequest,
    fake_llm,
    fake_sheets,
) -> None:
    fake_llm.return_value = None  # simulate AI unavailable

    result = await lead_service.process_lead(payload)

    # Should still return a valid classification from fallback
    assert result.lead_type in ("professional", "wireless", "consultation")
    assert result.summary
    assert result.lead_id


@pytest.mark.anyio()
async def test_invalid_llm_json_uses_fallback(
    lead_service: LeadProcessingService,
    payload: LeadRequest,
    fake_llm,
) -> None:
    # Return a dict that fails AIClassification validation (bad solution_type)
    fake_llm.return_value = {"solution_type": "unknown_value", "summary": ""}

    result = await lead_service.process_lead(payload)

    # Fallback kicks in — still returns valid lead_type
    assert result.lead_type in ("professional", "wireless", "consultation")


@pytest.mark.anyio()
async def test_sheets_failure_visible_in_result_but_does_not_crash(
    lead_service: LeadProcessingService,
    payload: LeadRequest,
    fake_sheets,
) -> None:
    from googleapiclient.errors import HttpError

    fake_sheets.should_raise = HttpError(
        resp=type("R", (), {"status": 503, "reason": "Service Unavailable"})(),
        content=b"error",
    )  # type: ignore[call-arg]

    result = await lead_service.process_lead(payload)

    # sheets_updated should be False, but the lead still processed
    assert result.sheets_updated is False
    assert result.lead_id  # lead still processed


@pytest.mark.anyio()
async def test_telegram_failure_does_not_block_lead_processing(
    lead_service: LeadProcessingService,
    payload: LeadRequest,
    fake_telegram,
) -> None:
    fake_telegram.should_fail = True

    result = await lead_service.process_lead(payload)

    # Telegram failed but lead was processed
    assert result.telegram_sent is False
    assert result.lead_id
    assert result.lead_type in ("professional", "wireless", "consultation")
