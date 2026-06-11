"""Happy-path tests for LeadProcessingService."""

from __future__ import annotations

import pytest

from backend.app.schemas import LeadRequest
from backend.app.services.lead_processing import LeadProcessingService


@pytest.fixture()
def full_payload() -> LeadRequest:
    return LeadRequest(
        name="Ivan Petrenko",
        phone="+38 (067) 123-45-67",
        email="IVAN@example.com",
        company="ABC Logistics",
        budget="3000 USD",
        message="Need CRM automation and Telegram notifications for managers.",
        source="landing_page",
        utm_source="facebook",
        utm_campaign="ai_test",
        session_id="sess-001",
    )


@pytest.mark.anyio()
async def test_happy_path_calls_all_fakes(
    lead_service: LeadProcessingService,
    full_payload: LeadRequest,
    fake_llm,
    fake_sheets,
    fake_telegram,
) -> None:
    await lead_service.process_lead(full_payload)

    # LLM was called
    assert len(fake_llm.calls) == 1

    # Sheets received one row
    assert len(fake_sheets.appended_rows) == 1
    row = fake_sheets.appended_rows[0]
    assert len(row) == 24  # exactly 24 columns (Leads!A:X)
    # New structured budget + utm_medium columns are persisted
    assert row[7] == 3000.0  # budget_value
    assert row[8] == "USD"  # budget_currency

    # Telegram was notified
    assert len(fake_telegram.sent_messages) == 1


@pytest.mark.anyio()
async def test_response_has_required_fields(
    lead_service: LeadProcessingService,
    full_payload: LeadRequest,
) -> None:
    result = await lead_service.process_lead(full_payload)

    assert result.lead_id
    assert result.request_id
    assert result.summary
    assert result.lead_type in ("professional", "wireless", "consultation")
    assert result.recommended_next_step


@pytest.mark.anyio()
async def test_phone_normalized_in_sheets_row(
    lead_service: LeadProcessingService,
    full_payload: LeadRequest,
    fake_sheets,
) -> None:
    await lead_service.process_lead(full_payload)
    row = fake_sheets.appended_rows[0]
    # Column C (index 2) is the normalized phone
    assert row[3] == "+380671234567"


@pytest.mark.anyio()
async def test_email_normalized_lowercase_in_sheets_row(
    lead_service: LeadProcessingService,
    full_payload: LeadRequest,
    fake_sheets,
) -> None:
    await lead_service.process_lead(full_payload)
    row = fake_sheets.appended_rows[0]
    # Column D (index 3) is the normalized email
    assert row[4] == "ivan@example.com"


@pytest.mark.anyio()
async def test_process_draft_returns_lead_and_session_id(
    lead_service: LeadProcessingService,
    full_payload: LeadRequest,
) -> None:
    result = await lead_service.process_draft(full_payload)

    assert result.lead_id
    assert result.session_id
    assert result.status == "draft_saved"


@pytest.mark.anyio()
async def test_gravity_payload_full_pipeline(
    lead_service: LeadProcessingService,
    fake_llm,
    fake_sheets,
    fake_telegram,
) -> None:
    """Gravity-specific fields flow through normalize → AI → Sheets → Telegram."""
    fake_llm.return_value = None  # force deterministic fallback

    payload = LeadRequest(
        name="Олександр",
        phone="+380671234567",
        email="test@example.com",
        object_type="apartment",
        area=120,
        interest=["smart_home", "electrical"],
        message="Хочу розумний дім у новобудові",
        source="gravity_website",
    )

    result = await lead_service.process_lead(payload, lead_id="test-gravity-1")

    assert result.lead_id == "test-gravity-1"
    assert result.status == "submitted"
    assert result.lead_type == "professional"  # 120m² + smart_home

    # Sheets row contains new columns
    assert len(fake_sheets.appended_rows) == 1
    row = fake_sheets.appended_rows[0]
    assert len(row) == 24
    assert row[14] == "apartment"  # object_type
    assert row[15] == 120.0  # area
    assert row[16] == "smart_home, electrical"  # interest

    # Telegram message contains Gravity fields
    assert len(fake_telegram.sent_messages) == 1
    msg = fake_telegram.sent_messages[0]
    assert "Квартира" in msg
    assert "120 м²" in msg
    assert "Smart Home" in msg
    assert "Gravity" in msg
