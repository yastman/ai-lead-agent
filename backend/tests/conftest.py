"""Shared fixtures for backend tests."""

from __future__ import annotations

from typing import Any

import pytest
from fastapi.testclient import TestClient

from backend.app.clients.google_sheets_client import GoogleSheetsClient
from backend.app.clients.litellm_client import LiteLLMClient
from backend.app.clients.telegram_notifier import TelegramNotifier
from backend.app.config import Settings
from backend.app.main import create_app, set_lead_service
from backend.app.services.lead_processing import LeadProcessingService

# ---------------------------------------------------------------------------
# Fake external clients
# ---------------------------------------------------------------------------


class FakeLiteLLMClient(LiteLLMClient):
    """Returns a fixed AI classification dict. Set ``return_value`` to override."""

    def __init__(self) -> None:
        # Don't call super().__init__ — we don't need a real model name here
        self.model = "fake"
        self.api_key = ""
        self.timeout = 5
        self.return_value: dict[str, Any] | None = {
            "summary": "Test summary",
            "client_need": "Test need",
            "urgency": "medium",
            "solution_type": "consultation",
            "classification_reason": "Test reason",
            "recommended_next_step": "Test next step",
        }
        self.calls: list[list[dict]] = []

    async def complete(self, messages: list[dict[str, str]]) -> dict[str, Any] | None:
        self.calls.append(messages)
        return self.return_value


class FakeGoogleSheetsClient(GoogleSheetsClient):
    """Records rows instead of calling Google."""

    def __init__(self) -> None:
        self.spreadsheet_id = "fake-spreadsheet-id"
        self.range_name = "Leads!A:U"
        self._service = None
        self.appended_rows: list[list[Any]] = []
        self.should_raise: Exception | None = None

    def _build_service(self) -> Any:
        return None  # not used

    def get_next_row_number(self) -> int:
        return len(self.appended_rows) + 1

    def append_row(self, row: list[Any]) -> dict[str, Any]:
        if self.should_raise:
            raise self.should_raise
        self.appended_rows.append(row)
        return {"updates": {"updatedRows": 1, "updatedRange": "Leads!A2:U2"}}


class FakeTelegramNotifier(TelegramNotifier):
    """Records send calls without hitting the Telegram API."""

    def __init__(self) -> None:
        self.bot_token = "fake-token"
        self.chat_id = "123456"
        self.timeout = 5
        self.sent_messages: list[dict] = []
        self.should_fail: bool = False

    def send(self, data: dict) -> bool:
        if self.should_fail:
            return False
        # Store the built message text so tests can assert on content
        self.sent_messages.append(self._build_message(data))
        return True


# ---------------------------------------------------------------------------
# Service fixture (injectable into tests)
# ---------------------------------------------------------------------------


@pytest.fixture()
def fake_llm() -> FakeLiteLLMClient:
    return FakeLiteLLMClient()


@pytest.fixture()
def fake_sheets() -> FakeGoogleSheetsClient:
    return FakeGoogleSheetsClient()


@pytest.fixture()
def fake_telegram() -> FakeTelegramNotifier:
    return FakeTelegramNotifier()


@pytest.fixture()
def lead_service(
    fake_llm: FakeLiteLLMClient,
    fake_sheets: FakeGoogleSheetsClient,
    fake_telegram: FakeTelegramNotifier,
) -> LeadProcessingService:
    return LeadProcessingService(
        llm_client=fake_llm,
        sheets_client=fake_sheets,
        telegram_notifier=fake_telegram,
        demo_mode=False,
    )


# ---------------------------------------------------------------------------
# API test client
# ---------------------------------------------------------------------------

TEST_API_KEY = "test-key"


@pytest.fixture()
def api_settings() -> Settings:
    return Settings(
        form_api_key=TEST_API_KEY,
        demo_mode=False,
        litellm_model="fake/model",
        google_sheets_spreadsheet_id="fake-id",
    )


@pytest.fixture()
def client(
    lead_service: LeadProcessingService,
    api_settings: Settings,
) -> TestClient:
    app = create_app(settings=api_settings)
    set_lead_service(lead_service)

    # Override the cached settings dependency so security checks use test-key
    from backend.app.config import get_settings

    app.dependency_overrides[get_settings] = lambda: api_settings
    return TestClient(app)


@pytest.fixture()
def api_key() -> str:
    return TEST_API_KEY
