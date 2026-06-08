"""TDD: POST /leads must return instantly (202) and run pipeline in background."""

from __future__ import annotations

from fastapi.testclient import TestClient

VALID_PAYLOAD = {
    "name": "Ярослав",
    "phone": "+380991234567",
    "email": "test@test.com",
    "message": "тест BackgroundTasks",
}

HEADERS = {"X-API-Key": "test-key", "Content-Type": "application/json"}


def test_submit_returns_202_immediately(client: TestClient) -> None:
    """POST /leads must return 202 Accepted with lead_id, not full AI result."""
    resp = client.post("/leads", json=VALID_PAYLOAD, headers=HEADERS)
    assert resp.status_code == 202
    body = resp.json()
    assert "lead_id" in body
    assert body["status"] == "accepted"


def test_submit_response_does_not_contain_ai_summary(client: TestClient) -> None:
    """202 response must NOT block on AI — no summary in instant response."""
    resp = client.post("/leads", json=VALID_PAYLOAD, headers=HEADERS)
    body = resp.json()
    # summary/lead_type come from AI — should not be in instant 202 response
    assert "summary" not in body
    assert "lead_type" not in body
