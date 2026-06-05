"""HTTP-level tests for /leads and /leads/draft endpoints."""

from __future__ import annotations

from fastapi.testclient import TestClient

VALID_PAYLOAD = {
    "name": "Ivan Petrenko",
    "phone": "+359888123456",
    "email": "ivan@example.com",
    "message": "Need CRM automation and integration tools",
    "budget": "3000 USD",
    "source": "landing_page",
    "session_id": "sess-api-test",
}


class TestSubmitLead:
    def test_valid_lead_returns_200_with_required_fields(
        self, client: TestClient, api_key: str
    ) -> None:
        response = client.post(
            "/leads", json=VALID_PAYLOAD, headers={"X-API-Key": api_key}
        )
        assert response.status_code == 200
        data = response.json()
        assert "lead_id" in data
        assert "request_id" in data
        assert "summary" in data
        assert "lead_type" in data
        assert "recommended_next_step" in data

    def test_missing_api_key_returns_401(self, client: TestClient) -> None:
        response = client.post("/leads", json=VALID_PAYLOAD)
        assert response.status_code == 401

    def test_wrong_api_key_returns_401(self, client: TestClient) -> None:
        response = client.post(
            "/leads", json=VALID_PAYLOAD, headers={"X-API-Key": "wrong-key"}
        )
        assert response.status_code == 401

    def test_missing_contact_returns_422(
        self, client: TestClient, api_key: str
    ) -> None:
        payload = {**VALID_PAYLOAD, "phone": "", "email": ""}
        response = client.post("/leads", json=payload, headers={"X-API-Key": api_key})
        assert response.status_code == 422

    def test_invalid_payload_returns_422(
        self, client: TestClient, api_key: str
    ) -> None:
        # Sending a non-JSON body
        response = client.post(
            "/leads",
            content="not-json",
            headers={"X-API-Key": api_key, "Content-Type": "application/json"},
        )
        assert response.status_code == 422

    def test_api_compat_route_works(self, client: TestClient, api_key: str) -> None:
        response = client.post(
            "/api/leads", json=VALID_PAYLOAD, headers={"X-API-Key": api_key}
        )
        assert response.status_code == 200


class TestDraftLead:
    def test_draft_without_contact_returns_204(self, client: TestClient) -> None:
        payload = {
            "name": "Anonymous",
            "phone": "",
            "email": "",
            "session_id": "sess-no-contact",
        }
        response = client.post("/leads/draft", json=payload)
        assert response.status_code == 204

    def test_draft_with_contact_returns_202_with_ids(self, client: TestClient) -> None:
        payload = {
            "name": "Draft User",
            "phone": "+359888999111",
            "email": "",
            "session_id": "sess-draft-001",
            "reason": "autosave",
        }
        response = client.post("/leads/draft", json=payload)
        assert response.status_code == 202
        data = response.json()
        assert "lead_id" in data
        assert "session_id" in data
        assert data["status"] == "draft_saved"

    def test_draft_does_not_require_api_key(self, client: TestClient) -> None:
        payload = {
            "phone": "+359888000111",
            "email": "",
            "session_id": "sess-no-auth",
        }
        response = client.post("/leads/draft", json=payload)
        # Should not return 401
        assert response.status_code in (202, 204)

    def test_api_compat_draft_route(self, client: TestClient) -> None:
        payload = {
            "name": "Draft Via API Prefix",
            "phone": "+359888777222",
            "email": "",
            "session_id": "sess-compat",
        }
        response = client.post("/api/leads/draft", json=payload)
        assert response.status_code == 202


class TestHealthEndpoint:
    def test_health_returns_ok(self, client: TestClient) -> None:
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}

    def test_health_does_not_require_api_key(self, client: TestClient) -> None:
        response = client.get("/health")
        assert response.status_code == 200
