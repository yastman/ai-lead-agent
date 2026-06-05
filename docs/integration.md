# Architecture Notes: FastAPI Lead Processing MVP

## 1. Overview

```
React form (Vite/Node)
  → POST /api/leads (Vite proxy → FastAPI :8000)
  → FastAPI Python monolith
    → Pydantic validation
    → Data normalization
    → LiteLLM AI summary + classification
    → Google Sheets append
    → Telegram notification
    → Structured JSON response
```

The frontend posts to relative `/api/*` paths. Vite proxies these to `http://localhost:8000` in local dev. In production, configure your reverse proxy (nginx/Caddy) the same way.

## 2. Monolith Core

`backend/app/services/lead_processing.py` — `LeadProcessingService`:

1. **Normalize** — phone to E.164, email to lowercase, budget parsed to value + currency, empty source → `"unknown"`.
2. **AI classify** — calls `LiteLLMClient.complete()` with a prompt; parses the JSON response with `AIClassification` (Pydantic); sanity-checks hot/warm/cold.
3. **Fallback** — if AI is unavailable or returns invalid JSON, `classify_lead()` (deterministic rules) is used.
4. **Sheets** — `GoogleSheetsClient.append_row()` writes the 19-column row per TZ §10.
5. **Telegram** — `TelegramNotifier.send()` posts an HTML-formatted message.
6. **Response** — returns `LeadResponse` (snake_case: `lead_id`, `request_id`, `summary`, `lead_type`, `recommended_next_step`, …).

## 3. Clients / Adapters

| Client | File | Notes |
|---|---|---|
| `LiteLLMClient` | `clients/litellm_client.py` | Calls `litellm.completion()`. Catches all LLM exceptions and returns `None` to trigger fallback. |
| `GoogleSheetsClient` | `clients/google_sheets_client.py` | Service account auth (inline key or key file). `append_row()` raises `HttpError` on API failure. |
| `TelegramNotifier` | `clients/telegram_notifier.py` | Raw `httpx` POST to Telegram Bot API. Returns `bool` — failure is logged, never re-raised. |

All three clients are injected into `LeadProcessingService` — tests use fake implementations from `backend/tests/conftest.py`.

## 4. Failure Behavior

| Failure | Behavior |
|---|---|
| AI unavailable / invalid JSON | Deterministic fallback; `lead_type` still returned |
| Google Sheets error | Logged; `sheets_updated: false` in response; demo mode skips gracefully |
| Telegram error | Logged; `telegram_sent: false`; lead processing continues |
| Missing API key (`/leads`) | `401 Unauthorized` |
| No contact info | `422` on `/leads`; `204` on `/leads/draft` |

## 5. Auth

- `POST /leads` — requires `X-API-Key` header matching `FORM_API_KEY`.
- `POST /leads/draft` — **unauthenticated** (beacon-compatible; `navigator.sendBeacon` cannot send custom headers).
- `GET /health` — unauthenticated.

## 6. Structured Logs

`structlog` is configured in `backend/app/observability.py`. Every step in the pipeline logs structured events:

```
lead_received, lead_processed, llm_response_ok, deterministic_fallback_used,
sheets_row_appended, sheets_append_failed, telegram_sent_ok, telegram_send_failed
```

## 7. Google Sheets Column Order (Leads!A:S — 19 columns)

| Col | Field |
|-----|-------|
| A | created_at |
| B | name |
| C | phone |
| D | email |
| E | company |
| F | budget_raw |
| G | budget_value |
| H | budget_currency |
| I | message |
| J | source |
| K | utm_source |
| L | utm_campaign |
| M | ai_summary |
| N | client_need |
| O | urgency |
| P | lead_type |
| Q | classification_reason |
| R | recommended_next_step |
| S | status |

## 8. Response Contract

`POST /leads` → 200:

```json
{
  "lead_id": "uuid",
  "request_id": "uuid",
  "summary": "...",
  "client_need": "...",
  "urgency": "medium",
  "lead_type": "hot",
  "classification_reason": "...",
  "recommended_next_step": "...",
  "status": "submitted",
  "sheets_updated": true,
  "telegram_sent": true
}
```

`POST /leads/draft` (with contact) → 202:

```json
{ "lead_id": "uuid", "session_id": "...", "status": "draft_saved" }
```

`POST /leads/draft` (no contact) → 204 No Content.
