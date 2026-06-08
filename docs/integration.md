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
2. **AI classify** — calls `LiteLLMClient.complete()` (async, wraps `litellm.acompletion`) with a prompt; parses the JSON response with `AIClassification` (Pydantic); sanity-checks hot/warm/cold.
3. **Fallback** — if AI is unavailable or returns invalid JSON, `classify_lead()` (deterministic rules) is used.
4. **Sheets** — `GoogleSheetsClient.append_row()` writes the 21-column row (`Leads!A:U`).
5. **Telegram** — `TelegramNotifier.send()` posts an HTML-formatted message.

`POST /leads` accepts the lead, returns `202 Accepted` (`LeadAcceptedResponse`) immediately, and runs steps 1-5 in a FastAPI `BackgroundTask` via `process_lead_background()` (a thin wrapper around `process_lead()`). Steps 4 and 5 run in parallel through `anyio`.

## 3. Clients / Adapters

| Client | File | Notes |
|---|---|---|
| `LiteLLMClient` | `clients/litellm_client.py` | Wraps `litellm.acompletion()` (async). Retries once without `response_format` if a provider rejects it; catches all LLM exceptions and returns `None` to trigger fallback. |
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

## 7. Google Sheets Column Order (Leads!A:U — 21 columns)

| Col | Field |
|-----|-------|
| A | lead_number (№) |
| B | created_at |
| C | name |
| D | phone |
| E | email |
| F | company |
| G | budget_raw |
| H | budget_value |
| I | budget_currency |
| J | message |
| K | source |
| L | utm_source |
| M | utm_campaign |
| N | utm_medium |
| O | ai_summary |
| P | client_need |
| Q | urgency |
| R | lead_type |
| S | classification_reason |
| T | recommended_next_step |
| U | status |

Draft (abandoned) leads use the same 21-column layout with empty AI fields and `status = "незавершена"`.

## 8. Response Contract

`POST /leads` → 202 Accepted (pipeline runs in the background):

```json
{
  "lead_id": "uuid",
  "status": "accepted",
  "message": "Заявку прийнято. Менеджер зв'яжеться з вами найближчим часом."
}
```

`POST /leads` with no contact info → 422.

`POST /leads/draft` (with contact) → 202:

```json
{ "lead_id": "uuid", "session_id": "...", "status": "draft_saved" }
```

`POST /leads/draft` (no contact) → 204 No Content.
