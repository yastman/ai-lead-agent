"""Tests for the RateLimitMiddleware on public lead endpoints."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from backend.app.config import Settings, get_settings
from backend.app.main import create_app, set_lead_service
from backend.app.services.lead_processing import LeadProcessingService


@pytest.fixture()
def limited_client(lead_service: LeadProcessingService) -> TestClient:
    settings = Settings(
        form_api_key="test-key",
        demo_mode=False,
        google_sheets_spreadsheet_id="",  # avoid Sheets work in draft path
        rate_limit_per_minute=2,
    )
    app = create_app(settings=settings)
    set_lead_service(lead_service)
    app.dependency_overrides[get_settings] = lambda: settings
    return TestClient(app)


_DRAFT = {"phone": "+380991234567", "email": "", "session_id": "s", "reason": "autosave"}


def test_draft_endpoint_rate_limited_after_limit(limited_client: TestClient) -> None:
    assert limited_client.post("/leads/draft", json=_DRAFT).status_code == 202
    assert limited_client.post("/leads/draft", json=_DRAFT).status_code == 202
    # Third request within the window exceeds limit=2 → 429.
    blocked = limited_client.post("/leads/draft", json=_DRAFT)
    assert blocked.status_code == 429
    assert "Retry-After" in blocked.headers


def test_health_endpoint_not_rate_limited(limited_client: TestClient) -> None:
    # GET /health is not a lead endpoint → never limited.
    for _ in range(5):
        assert limited_client.get("/health").status_code == 200
