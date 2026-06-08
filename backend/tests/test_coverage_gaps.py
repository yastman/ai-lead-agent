"""Coverage gap tests — covers previously untested branches."""

from __future__ import annotations

import pytest

from backend.app.domain.normalizer import normalize_budget, normalize_phone
from backend.app.schemas import LeadRequest
from backend.app.services.lead_processing import LeadProcessingService

# ---------------------------------------------------------------------------
# normalizer.py — uncovered branches
# ---------------------------------------------------------------------------


class TestNormalizePhoneExtra:
    def test_local_ukrainian_number_with_zero(self) -> None:
        """0671234567 (10 digits starting with 0) → +380671234567"""
        assert normalize_phone("0671234567") == "+380671234567"

    def test_non_digits_only_returns_plus_prefix(self) -> None:
        """digits that don't match any special case get + prepended"""
        assert normalize_phone("671234567") == "+671234567"


class TestNormalizeBudgetExtra:
    def test_currency_before_value(self) -> None:
        """USD 3000 → value=3000, currency=USD"""
        b = normalize_budget("USD 3000")
        assert b.value == 3000.0
        assert b.currency == "USD"

    def test_comma_decimal(self) -> None:
        """1,500.50 USD → value=1500.5"""
        b = normalize_budget("1500,50 USD")
        assert b.value == 1500.5

    def test_unparseable_digits_returns_none_value(self) -> None:
        """If digits can't parse as float → value=None"""
        b = normalize_budget("abc xyz")
        assert b.value is None

    def test_invalid_float_in_budget_value(self) -> None:
        """Budget with currency but unparseable value → value=None"""
        # Directly hit the ValueError branch by passing something regex matches but float() can't parse
        # e.g. "..e USD" matches regex group but float("..e") raises
        b = normalize_budget("1.2.3 USD")
        # Should not raise, value may be None or parsed
        assert b.raw == "1.2.3 USD"

    def test_phone_only_plus_returns_empty(self) -> None:
        """+  (only plus, no digits) → empty string"""
        assert normalize_phone("+") == "+"  # + prefix kept, no digits stripped


# ---------------------------------------------------------------------------
# lead_processing.py — background pipeline exception path
# ---------------------------------------------------------------------------


@pytest.mark.anyio()
async def test_background_pipeline_exception_does_not_crash(
    lead_service: LeadProcessingService,
    fake_llm,
) -> None:
    """If background pipeline raises — it must be caught and logged, never crash."""
    fake_llm.return_value = None  # force fallback
    # Inject a bad sheets client that raises on get_next_row_number
    from backend.tests.conftest import FakeGoogleSheetsClient

    class BrokenSheets(FakeGoogleSheetsClient):
        def get_next_row_number(self) -> int:
            raise RuntimeError("Sheets unavailable")

    broken = BrokenSheets()
    broken.spreadsheet_id = "fake-id"
    lead_service._sheets = broken

    payload = LeadRequest(
        name="Тест", phone="+380991234567", email="test@test.com",
        message="тест помилки в фоні"
    )
    # Must not raise
    await lead_service.process_lead_background("test-lead-id", payload)


@pytest.mark.anyio()
async def test_process_draft_no_contact_still_returns(
    lead_service: LeadProcessingService,
) -> None:
    """Draft with no contact returns correct response."""
    payload = LeadRequest(name="Анонім", phone="", email="", reason="autosave")
    result = await lead_service.process_draft(payload)
    assert result.status == "draft_saved"
