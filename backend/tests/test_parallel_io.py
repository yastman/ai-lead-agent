"""TDD: Sheets and Telegram calls must run in parallel (not sequentially)."""

from __future__ import annotations

import time
from typing import Any

import pytest

from backend.app.clients.litellm_client import LiteLLMClient
from backend.app.schemas import LeadRequest
from backend.app.services.lead_processing import LeadProcessingService
from backend.tests.conftest import FakeGoogleSheetsClient, FakeTelegramNotifier


class SlowFakeSheetsClient(FakeGoogleSheetsClient):
    """Simulates a 1-second Sheets API call."""
    def append_row(self, row: list[Any]) -> dict[str, Any]:
        time.sleep(1.0)
        return super().append_row(row)


class SlowFakeTelegramNotifier(FakeTelegramNotifier):
    """Simulates a 1-second Telegram API call."""
    def send(self, data: dict) -> bool:
        time.sleep(1.0)
        return super().send(data)


class InstantLLMClient(LiteLLMClient):
    """Returns immediately without calling the real API."""
    def __init__(self):
        super().__init__(model="fake")

    async def complete(self, messages):
        return {
            "summary": "Тест паралельності",
            "client_need": "тест",
            "urgency": "medium",
            "lead_type": "warm",
            "classification_reason": "тест",
            "recommended_next_step": "тест",
        }


@pytest.mark.anyio()
async def test_sheets_and_telegram_run_in_parallel() -> None:
    """With parallel execution, 1s Sheets + 1s Telegram should take ~1s, not ~2s."""
    slow_sheets = SlowFakeSheetsClient()
    slow_sheets.spreadsheet_id = "fake-id"
    slow_telegram = SlowFakeTelegramNotifier()

    service = LeadProcessingService(
        llm_client=InstantLLMClient(),
        sheets_client=slow_sheets,
        telegram_notifier=slow_telegram,
        demo_mode=False,
    )

    payload = LeadRequest(
        name="Тест",
        phone="+380991234567",
        email="test@test.com",
        message="тест паралельності Sheets і Telegram",
    )

    start = time.perf_counter()
    await service.process_lead(payload)
    elapsed = time.perf_counter() - start

    # Sequential would take ~2s, parallel should take ~1s (+buffer)
    assert elapsed < 1.5, f"Took {elapsed:.2f}s — Sheets and Telegram are NOT running in parallel"
