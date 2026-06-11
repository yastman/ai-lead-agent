"""Unit tests for the external-service client adapters.

These exercise the real client code paths (HTTP/SDK calls are faked at the
boundary) that the service-level tests skip via conftest fakes.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from backend.app.clients.google_sheets_client import GoogleSheetsClient
from backend.app.clients.litellm_client import LiteLLMClient
from backend.app.clients.telegram_notifier import TelegramNotifier

# ---------------------------------------------------------------------------
# TelegramNotifier
# ---------------------------------------------------------------------------


def test_telegram_not_configured_returns_false() -> None:
    notifier = TelegramNotifier(bot_token="", chat_id="")
    assert notifier.send({"name": "X"}) is False


def test_telegram_message_includes_budget_and_draft_marker() -> None:
    notifier = TelegramNotifier(bot_token="t", chat_id="c")
    msg = notifier._build_message(
        {"name": "Іван", "lead_type": "DRAFT WARM", "budget_raw": "3000 USD"}
    )
    assert "🔔" in msg  # draft marker
    assert "3000 USD" in msg


def test_telegram_send_success(monkeypatch: pytest.MonkeyPatch) -> None:
    notifier = TelegramNotifier(bot_token="t", chat_id="c")
    captured: dict = {}

    class FakeResponse:
        status_code = 200
        is_success = True

        def json(self) -> dict:
            return {"ok": True}

    class FakeClient:
        def __init__(self, *a, **kw) -> None: ...
        def __enter__(self) -> FakeClient:
            return self

        def __exit__(self, *a) -> None: ...
        def post(self, url, json):
            captured["url"] = url
            captured["json"] = json
            return FakeResponse()

    monkeypatch.setattr("backend.app.clients.telegram_notifier.httpx.Client", FakeClient)
    assert notifier.send({"name": "Іван", "lead_type": "HOT"}) is True
    assert captured["json"]["chat_id"] == "c"


def test_telegram_send_api_error_returns_false(monkeypatch: pytest.MonkeyPatch) -> None:
    notifier = TelegramNotifier(bot_token="t", chat_id="c")

    class FakeResponse:
        status_code = 400
        is_success = False

        def json(self) -> dict:
            return {"ok": False, "description": "bad request"}

    class FakeClient:
        def __init__(self, *a, **kw) -> None: ...
        def __enter__(self) -> FakeClient:
            return self

        def __exit__(self, *a) -> None: ...
        def post(self, url, json):
            return FakeResponse()

    monkeypatch.setattr("backend.app.clients.telegram_notifier.httpx.Client", FakeClient)
    assert notifier.send({"name": "X", "lead_type": "COLD"}) is False


def test_telegram_long_message_is_truncated(monkeypatch: pytest.MonkeyPatch) -> None:
    notifier = TelegramNotifier(bot_token="t", chat_id="c")
    sent: dict = {}

    class FakeResponse:
        status_code = 200
        is_success = True

        def json(self) -> dict:
            return {"ok": True}

    class FakeClient:
        def __init__(self, *a, **kw) -> None: ...
        def __enter__(self) -> FakeClient:
            return self

        def __exit__(self, *a) -> None: ...
        def post(self, url, json):
            sent.update(json)
            return FakeResponse()

    monkeypatch.setattr("backend.app.clients.telegram_notifier.httpx.Client", FakeClient)
    notifier.send({"name": "X", "lead_type": "HOT", "summary": "д" * 5000})
    assert len(sent["text"]) <= 4096


# ---------------------------------------------------------------------------
# LiteLLMClient
# ---------------------------------------------------------------------------


def _fake_response(content: str) -> SimpleNamespace:
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=content))]
    )


@pytest.mark.anyio()
async def test_litellm_parses_json(monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_acompletion(**kwargs):
        return _fake_response('{"lead_type": "hot"}')

    monkeypatch.setattr(
        "backend.app.clients.litellm_client.litellm.acompletion", fake_acompletion
    )
    client = LiteLLMClient(model="x")
    result = await client.complete([{"role": "user", "content": "hi"}])
    assert result == {"lead_type": "hot"}


@pytest.mark.anyio()
async def test_litellm_retries_without_response_format(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """First call (with response_format) fails → retried without it."""
    calls: list[bool] = []

    async def fake_acompletion(**kwargs):
        used_rf = "response_format" in kwargs
        calls.append(used_rf)
        if used_rf:
            raise RuntimeError("response_format unsupported")
        return _fake_response('{"summary": "ok"}')

    monkeypatch.setattr(
        "backend.app.clients.litellm_client.litellm.acompletion", fake_acompletion
    )
    client = LiteLLMClient(model="x", api_key="k")
    result = await client.complete([{"role": "user", "content": "hi"}])
    assert result == {"summary": "ok"}
    assert calls == [True, False]  # tried with, then without


@pytest.mark.anyio()
async def test_litellm_returns_none_on_total_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_acompletion(**kwargs):
        raise RuntimeError("provider down")

    monkeypatch.setattr(
        "backend.app.clients.litellm_client.litellm.acompletion", fake_acompletion
    )
    client = LiteLLMClient(model="x")
    assert await client.complete([{"role": "user", "content": "hi"}]) is None


@pytest.mark.anyio()
async def test_litellm_invalid_json_returns_none(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_acompletion(**kwargs):
        return _fake_response("not json")

    monkeypatch.setattr(
        "backend.app.clients.litellm_client.litellm.acompletion", fake_acompletion
    )
    client = LiteLLMClient(model="x")
    assert await client.complete([{"role": "user", "content": "hi"}]) is None


# ---------------------------------------------------------------------------
# GoogleSheetsClient
# ---------------------------------------------------------------------------


class _FakeValues:
    def __init__(self, store: dict) -> None:
        self._store = store

    def get(self, spreadsheetId, range):
        return SimpleNamespace(execute=lambda: {"values": self._store.get("rows", [])})

    def append(self, spreadsheetId, range, valueInputOption, insertDataOption, body):
        self._store.setdefault("appended", []).append(body["values"][0])
        return SimpleNamespace(
            execute=lambda: {"updates": {"updatedRows": 1, "updatedRange": "Leads!A2:U2"}}
        )


class _FakeService:
    def __init__(self, store: dict) -> None:
        self._store = store

    def spreadsheets(self):
        return SimpleNamespace(values=lambda: _FakeValues(self._store))


def test_sheets_next_row_number_from_existing_rows() -> None:
    client = GoogleSheetsClient(spreadsheet_id="id")
    client._service = _FakeService({"rows": [["Дата"], ["11.06"], ["11.06"], ["11.06"]]})
    assert client.get_next_row_number() == 5  # 4 rows + 1


def test_sheets_next_row_number_empty_sheet() -> None:
    client = GoogleSheetsClient(spreadsheet_id="id")
    client._service = _FakeService({"rows": []})
    assert client.get_next_row_number() == 1


def test_sheets_append_row_records_values() -> None:
    store: dict = {}
    client = GoogleSheetsClient(spreadsheet_id="id")
    client._service = _FakeService(store)
    result = client.append_row([1, "2025", "Іван"])
    assert result["updates"]["updatedRows"] == 1
    assert store["appended"][0] == [1, "2025", "Іван"]


def test_sheets_build_service_requires_credentials() -> None:
    client = GoogleSheetsClient(spreadsheet_id="id")
    with pytest.raises(ValueError, match="credentials not configured"):
        client._build_service()
