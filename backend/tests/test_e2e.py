"""E2E tests — hit real Google Sheets + Telegram.

Run separately:  make test-e2e
Requires valid .env with GOOGLE_SHEETS_SPREADSHEET_ID, TELEGRAM_BOT_TOKEN, etc.
"""

from __future__ import annotations

import pytest

from backend.app.clients.google_sheets_client import GoogleSheetsClient
from backend.app.clients.litellm_client import LiteLLMClient
from backend.app.clients.telegram_notifier import TelegramNotifier
from backend.app.config import Settings
from backend.app.schemas import LeadRequest
from backend.app.services.lead_processing import LeadProcessingService


@pytest.fixture(scope="module")
def settings() -> Settings:
    return Settings()


@pytest.fixture(scope="module")
def sheets_client(settings: Settings) -> GoogleSheetsClient:
    return GoogleSheetsClient(
        spreadsheet_id=settings.google_sheets_spreadsheet_id,
        range_name=settings.google_sheets_range,
        service_account_email=settings.google_service_account_email,
        private_key=settings.google_private_key,
        key_file=settings.google_service_account_key_file,
    )


@pytest.fixture(scope="module")
def telegram(settings: Settings) -> TelegramNotifier:
    return TelegramNotifier(
        bot_token=settings.telegram_bot_token,
        chat_id=settings.telegram_chat_id,
    )


@pytest.fixture(scope="module")
def llm(settings: Settings) -> LiteLLMClient:
    return LiteLLMClient(
        model=settings.litellm_model,
        api_key=settings.openai_api_key,
    )


@pytest.fixture(scope="module")
def service(llm, sheets_client, telegram) -> LeadProcessingService:
    return LeadProcessingService(
        llm_client=llm,
        sheets_client=sheets_client,
        telegram_notifier=telegram,
        demo_mode=False,
    )


def _gravity_payload() -> LeadRequest:
    return LeadRequest(
        name="E2E Тест",
        phone="+380991112233",
        email="e2e@test.com",
        object_type="house",
        area=180,
        interest=["smart_home", "energy_independence"],
        message="E2E тест: будинок 180м², хочу smart home та енергонезалежність.",
        source="e2e_test",
    )


# ── Google Sheets ────────────────────────────────────────────────────────────


class TestGoogleSheetsE2E:
    def test_sheet_is_accessible(self, sheets_client: GoogleSheetsClient) -> None:
        service = sheets_client._build_service()
        result = (
            service.spreadsheets()
            .values()
            .get(
                spreadsheetId=sheets_client.spreadsheet_id,
                range="Leads!A1:K1",
            )
            .execute()
        )
        headers = result.get("values", [[]])[0]
        assert len(headers) == 11
        assert headers[0] == "Дата"
        assert headers[7] == "Тип рішення"

    def test_row_count_before_submit(
        self, sheets_client: GoogleSheetsClient
    ) -> None:
        before = sheets_client.get_next_row_number()
        assert before >= 1


# ── Telegram ─────────────────────────────────────────────────────────────────


class TestTelegramE2E:
    def test_send_ping(self, telegram: TelegramNotifier) -> None:
        ok = telegram.send(
            {
                "name": "E2E Ping",
                "phone": "+380000000000",
                "email": "",
                "object_type": "apartment",
                "area": 50,
                "interest": ["wireless"],
                "summary": "E2E connectivity check",
                "urgency": "low",
                "lead_type": "DRAFT consultation",
                "solution_type": "consultation",
                "recommended_next_step": "Ignore — test ping.",
                "lead_number": 0,
            }
        )
        assert ok is True


# ── Full pipeline ────────────────────────────────────────────────────────────


class TestFullPipelineE2E:
    @pytest.mark.anyio()
    async def test_gravity_lead_writes_sheets_and_telegram(
        self,
        service: LeadProcessingService,
        sheets_client: GoogleSheetsClient,
        telegram: TelegramNotifier,
    ) -> None:
        before_rows = sheets_client.get_next_row_number()

        result = await service.process_lead(
            _gravity_payload(), lead_id="e2e-gravity-test"
        )

        assert result.status == "submitted"
        assert result.lead_type in ("professional", "wireless", "consultation")

        # Sheets: new row appeared
        after_rows = sheets_client.get_next_row_number()
        assert after_rows >= before_rows + 1

        # Verify the last row content
        svc = sheets_client._build_service()
        resp = (
            svc.spreadsheets()
            .values()
            .get(
                spreadsheetId=sheets_client.spreadsheet_id,
                range=f"Leads!A{after_rows - 1}:K{after_rows - 1}",
            )
            .execute()
        )
        row = resp.get("values", [[]])[0]
        assert row[1] == "E2E Тест"
        assert row[2] == "+380991112233"
        assert row[3] == "house"
        assert row[4] == "180"
        assert "smart_home" in row[5]
        assert row[7] in ("professional", "wireless", "consultation")
        assert row[9] == "нова"
