# Bolgarsky Dom — Lead Processing MVP

React lead form + FastAPI Python backend that processes submissions, generates AI summaries, writes to Google Sheets, and sends Telegram notifications.

```
React form → FastAPI → validation + normalization → LiteLLM AI → Google Sheets + Telegram
```

## Stack

| Layer | Tech |
|---|---|
| UI | React 19 + Vite + Tailwind CSS |
| Backend | FastAPI + Python 3.12 + Pydantic v2 |
| AI | LiteLLM (OpenAI / Claude / Gemini) |
| Persistence | Google Sheets |
| Notifications | Telegram Bot API |
| Logs | structlog |

## Project Structure

```text
src/                    # React form (Vite)
  features/lead-form/
    api/leadApi.js      # fetch wrappers (→ /api/leads)
    components/         # LeadForm, PhoneInput, FormStatus, …
    hooks/              # useLeadForm, useLeadSession
    constants.js        # PHONE_COUNTRY (+359), labels
    utils.js            # buildE164Phone, isValidEmail

backend/
  app/
    main.py             # FastAPI app factory + GET /health
    config.py           # Settings (pydantic-settings, .env)
    schemas.py          # Pydantic request/response models
    routers/leads.py    # POST /leads, POST /leads/draft
    services/lead_processing.py   # pipeline orchestration
    clients/            # LiteLLMClient, GoogleSheetsClient, TelegramNotifier
    domain/             # normalizer.py, classifier.py
    security.py         # X-API-Key auth
    observability.py    # structlog config
  tests/                # pytest + anyio (fake clients)
  pyproject.toml
  requirements.txt

examples/
  lead.payload.json     # sample test payload

docs/
  integration.md        # architecture, failure behavior, column map
```

## Quick Start

### 1. Clone and install dependencies

```bash
# Frontend
npm install

# Backend (using uv)
uv venv backend/.venv --python 3.12
uv pip install --python backend/.venv -r backend/requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env — set FORM_API_KEY, OPENAI_API_KEY, Google Sheets, Telegram vars
```

### 3. Run FastAPI backend

```bash
backend/.venv/bin/python -m uvicorn backend.app.main:app --reload --port 8000
```

### 4. Run React frontend (in a second terminal)

```bash
npm run dev
```

Vite runs on `http://localhost:5173`. All `/api/*` requests are proxied to FastAPI on `:8000`.

## curl Example

```bash
curl -X POST http://localhost:8000/leads \
  -H "Content-Type: application/json" \
  -H "X-API-Key: change-me" \
  -d @examples/lead.payload.json
```

Response:

```json
{
  "lead_id": "uuid",
  "request_id": "uuid",
  "summary": "Client needs CRM automation…",
  "lead_type": "hot",
  "recommended_next_step": "Contact client within 1 business day."
}
```

## Google Sheets Setup

1. Create a Google Cloud project, enable the **Sheets API**.
2. Create a **Service Account**, download the JSON key.
3. Share the target spreadsheet with the service account email (Editor access).
4. Set in `.env`:

   ```
   GOOGLE_SHEETS_SPREADSHEET_ID=<your-sheet-id>
   GOOGLE_SERVICE_ACCOUNT_EMAIL=<sa@project.iam.gserviceaccount.com>
   GOOGLE_PRIVATE_KEY=<private_key with \n as literal escape>
   ```

   The private key from the JSON file contains real newlines — replace them with `\n` for the single-line `.env` format; the app un-escapes them at load time.

## Telegram Setup

1. Create a bot via [@BotFather](https://t.me/BotFather), get the token.
2. Get your `chat_id` (send a message to the bot, then call `getUpdates`).
3. Set in `.env`:

   ```
   TELEGRAM_BOT_TOKEN=<token>
   TELEGRAM_CHAT_ID=<chat_id>
   ```

## LiteLLM Model Configuration

The `LITELLM_MODEL` variable uses the `provider/model` format:

| Provider | Value |
|---|---|
| OpenAI (default) | `openai/gpt-4o-mini` |
| Anthropic | `anthropic/claude-3-haiku-20240307` |
| Google | `gemini/gemini-1.5-flash` |

## Demo Mode

Set `DEMO_MODE=true` (default) to run the pipeline without crashing when Google Sheets or Telegram are not configured. Sheets appends are silently skipped; Telegram failures are logged but ignored.

## Running Tests

```bash
# Backend
backend/.venv/bin/python -m pytest backend/tests/ -v

# Frontend
npm test

# Lint
backend/.venv/bin/ruff check backend/
npm run lint
```

## Auth

- `POST /leads` — requires `X-API-Key` header matching `FORM_API_KEY`.
- `POST /leads/draft` — **no auth** (beacon-compatible: `navigator.sendBeacon` cannot send custom headers).
- `GET /health` — no auth.

## What the Form Does

- Validates that at least phone or email is provided.
- Builds the full E.164 phone (`+359` Bulgarian prefix + typed digits) before sending.
- Autosaves to `localStorage` — the visitor sees their progress on return.
- Every ~6 seconds after contact data is entered, `POST /api/leads/draft` fires an autosave.
- On `beforeunload`, `navigator.sendBeacon` captures users who close the tab.
- On final submit, `POST /api/leads` runs the full pipeline.
- Session (`sessionId`/`leadId`) is persisted in `localStorage` — draft sends update the same server-side record.

See [docs/integration.md](./docs/integration.md) for pipeline details, failure behavior, and the 19-column Sheets schema.
