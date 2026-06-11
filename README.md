# Gravity Smart Home — Lead Processing MVP

[![CI](https://github.com/yastman/ai-lead-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/yastman/ai-lead-agent/actions/workflows/ci.yml)

🌐 **Language / Мова / Язык:** [🇬🇧 English](README.md) · [🇺🇦 Українська](README.ua.md) · [🇷🇺 Русский](README.ru.md)

> **AI-first lead processing pipeline** — website form → FastAPI → AI classification → Google Sheets + Telegram.

**Stack:** React 19 · FastAPI · Python 3.12 · LiteLLM (Cerebras GLM-4.7) · Google Sheets · Telegram Bot

```
Gravity form → POST /leads → instant 202 response
                   ↓ BackgroundTasks (async)
         AI: professional / wireless / consultation
                   ↓
     Google Sheets ‖ Telegram  (parallel)
```

---

## Quick Start (one command)

```bash
make dev
```

Opens:
- **Form:** http://localhost:5173
- **API docs:** http://localhost:8000/docs

---

## All Commands

| Command | What it does |
|---|---|
| `make dev` | Start backend + frontend |
| `make test` | Unit tests (backend + frontend) |
| `make test-e2e` | E2E tests (real Google Sheets + Telegram) |
| `make test-all` | All tests |
| `make lint` | Linters |
| `make lint-fix` | Auto-fix linters |
| `make clean` | Stop servers |
| `make kill` | Kill ports 8000/5173 |

---

## Form Fields

| Field | Type | Description |
|---|---|---|
| Name | text | Client name |
| Phone | phone | Phone (E.164) |
| Object type | select | apartment / house / commercial |
| Area | number | Area in m² |
| Interest | multi-select | Smart Home / Electrical / Energy Independence / Wireless |
| Comment | textarea | Free text |

---

## AI Classification

LLM analyzes the request and determines the solution type:

| Type | Criteria | Next Step |
|---|---|---|
| **Professional Smart Home** | Area ≥100m² + smart home or commercial | Call to clarify repair stage and request floor plan |
| **Wireless** | Area <100m² + wireless interest | Offer wireless kit, clarify room count |
| **Consultation** | Everything else or insufficient data | Call for consultation |

Fallback if AI unavailable — deterministic rules based on area and interests.

---

## Telegram Message

```
🆕 Gravity Request #5

🔥 Professional Smart Home

👤 Oleksandr
📞 +380671234567
🏠 Apartment — 120 m²
🎯 Smart Home + Electrical

💬 Lighting and climate automation in a 120 m² apartment.

✅ Call to clarify repair stage and request floor plan.
```

---

## Google Sheets

11 columns (A–K):

| # | Column |
|---|---|
| 1 | Date |
| 2 | Name |
| 3 | Phone |
| 4 | Object type |
| 5 | Area (m²) |
| 6 | Interest |
| 7 | Comment |
| 8 | Solution type |
| 9 | Next step |
| 10 | Status |
| 11 | Manager |

---

## API

```bash
curl -X POST http://localhost:8000/leads \
  -H "Content-Type: application/json" \
  -H "X-API-Key: change-me" \
  -d @examples/lead.payload.json
```

| Endpoint | Auth | Description |
|---|---|---|
| `POST /leads` | X-API-Key | Submit lead |
| `POST /leads/draft` | none | Auto-save draft |
| `GET /health` | none | Health check |

---

## Configuration

### `.env`

```env
FORM_API_KEY=change-me
VITE_FORM_API_KEY=change-me

LITELLM_MODEL=cerebras/zai-glm-4.7
CEREBRAS_API_KEY=your-key

GOOGLE_SHEETS_SPREADSHEET_ID=your-sheet-id
GOOGLE_SHEETS_RANGE=Leads!A:K
GOOGLE_SERVICE_ACCOUNT_KEY_FILE=path/to/service-account.json

TELEGRAM_BOT_TOKEN=your-token
TELEGRAM_CHAT_ID=your-chat-id
```

### Google Sheets

1. Create a Google Cloud project, enable **Sheets API**.
2. Create a **Service Account**, download JSON key.
3. Share the spreadsheet with the service account email (Editor).

### Telegram

1. Create a bot via [@BotFather](https://t.me/BotFather).
2. Get `chat_id`: send a message to the bot → call `getUpdates`.

---

## Tests

```bash
make test       # unit (113 backend + 29 frontend)
make test-e2e   # E2E (real Sheets + Telegram)
make test-all   # everything
```

---

## Project Structure

```
├── Makefile                        # Run commands
├── package.json                    # npm + concurrently
├── .env                            # Environment variables
├── src/                            # React form (Vite)
│   └── features/lead-form/
│       ├── components/             # LeadForm, ObjectTypeSelect, AreaInput, InterestSelect
│       ├── hooks/                  # useLeadForm, useLeadSession
│       └── api/leadApi.js
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI app
│   │   ├── schemas.py              # Pydantic models
│   │   ├── services/lead_processing.py  # Pipeline orchestration
│   │   ├── clients/                # LiteLLM, GoogleSheets, Telegram
│   │   └── domain/                 # normalizer, classifier
│   └── tests/
│       ├── test_*.py               # Unit tests (113)
│       └── test_e2e.py             # E2E tests (5)
└── examples/lead.payload.json      # Example payload
```

---

## MVP Scope

Intentionally not implemented:

- PostgreSQL / Redis / Celery
- Microservices
- Admin panel (Google Sheets serves this role)
- Docker / K8s
