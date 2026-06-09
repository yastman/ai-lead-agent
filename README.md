# 🤖 AI Lead Agent

[![CI](https://github.com/yastman/ai-lead-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/yastman/ai-lead-agent/actions/workflows/ci.yml)

🌐 **Language / Мова / Язык:** [🇬🇧 English](#-ai-lead-agent) · [🇺🇦 Українська](#-українська) · [🇷🇺 Русский](#-русский)

---

> **AI-first lead processing pipeline** — React form → FastAPI → LLM analysis → Google Sheets + Telegram, all async.

**Stack:** React 19 · FastAPI · Python 3.12 · LiteLLM (GLM / GPT / Claude / Gemini) · Google Sheets · Telegram Bot

```
React Form → POST /leads → 202 instant response
                 ↓ BackgroundTasks (async)
           LLM summary + classification
                 ↓
     Google Sheets ‖ Telegram  (parallel)
```

---

## Features

- ⚡ **Non-blocking** — 202 response in ~20ms, all AI/IO runs in background
- 🧠 **AI classification** — LLM classifies lead as 🔥 HOT / 🌤 WARM / ❄️ COLD with reasoning
- 🔄 **Provider-agnostic** — swap model via single env var (Cerebras, OpenAI, Anthropic, Google)
- 📊 **Google Sheets** — 21-column lead table, auto-numbered rows
- 📱 **Telegram** — instant formatted notification per lead
- 🔔 **Abandoned leads** — `beforeunload` beacon captures incomplete submissions
- 🛡 **Secure** — X-API-Key auth, rate limiting, input validation, secrets scanning in CI

---

## Tech Stack

| Layer | Technology |
|---|---|
| UI | React 19 + Vite + Tailwind CSS + react-phone-input-2 |
| Backend | FastAPI + Python 3.12 + Pydantic v2 |
| AI | LiteLLM → Cerebras GLM-4.7 (or OpenAI / Claude / Gemini) |
| Persistence | Google Sheets API (21 columns) |
| Notifications | Telegram Bot API |
| Async | anyio + FastAPI BackgroundTasks |
| Observability | structlog |
| Tests | pytest + anyio (85% coverage) · vitest (29 frontend tests) |
| CI | GitHub Actions · Ruff · mypy · pip-audit · Biome |

---

## Quick Start

### 1. Install dependencies

```bash
npm install

uv venv backend/.venv --python 3.12
uv pip install --python backend/.venv -r backend/requirements.txt
```

### 2. Configure `.env`

```bash
cp .env.example .env
```

Minimum config:

```env
FORM_API_KEY=change-me
VITE_FORM_API_KEY=change-me

LITELLM_MODEL=cerebras/zai-glm-4.7
CEREBRAS_API_KEY=your-key

GOOGLE_SHEETS_SPREADSHEET_ID=your-sheet-id
GOOGLE_SERVICE_ACCOUNT_KEY_FILE=path/to/service-account.json

TELEGRAM_BOT_TOKEN=your-token
TELEGRAM_CHAT_ID=your-chat-id
```

### 3. Run backend

```bash
backend/.venv/bin/python -m uvicorn backend.app.main:app --reload --port 8000
```

### 4. Run frontend

```bash
npm run dev
```

Vite dev server: `http://localhost:5173`. All `/api/*` requests proxied to FastAPI `:8000`.

---

## API

```bash
# Submit lead
curl -X POST http://localhost:8000/leads \
  -H "Content-Type: application/json" \
  -H "X-API-Key: change-me" \
  -d @examples/lead.payload.json
```

Instant response (~20ms):

```json
{
  "lead_id": "uuid",
  "status": "accepted",
  "message": "Lead accepted."
}
```

AI summary, Google Sheets write, and Telegram notification run asynchronously after the response.

| Endpoint | Auth | Description |
|---|---|---|
| `POST /leads` | X-API-Key | Submit lead (full pipeline) |
| `POST /leads/draft` | none | Auto-save draft (beacon-compatible) |
| `GET /health` | none | Health check |

---

## AI Lead Classification

LLM returns structured JSON per lead:

| Field | Values |
|---|---|
| `lead_type` | `hot` / `warm` / `cold` |
| `urgency` | `low` / `medium` / `high` |
| `summary` | 1-sentence task description |
| `client_need` | 3-5 words |
| `recommended_next_step` | action for sales |

Deterministic fallback if LLM is unavailable:

```
No contact → COLD
Budget + message > 20 chars → HOT
Message > 20 chars → WARM
Otherwise → COLD
```

---

## AI Models

Set `LITELLM_MODEL` in format `provider/model`:

| Provider | Value |
|---|---|
| Cerebras (default) | `cerebras/zai-glm-4.7` |
| OpenAI | `openai/gpt-4o-mini` |
| Anthropic | `anthropic/claude-3-haiku-20240307` |
| Google | `gemini/gemini-1.5-flash` |

---

## Google Sheets Setup

1. Create a Google Cloud project, enable **Sheets API**.
2. Create a **Service Account**, download the JSON key.
3. Share the spreadsheet with the service account email (Editor).
4. Set env vars:
   ```env
   GOOGLE_SHEETS_SPREADSHEET_ID=<id from sheet URL>
   GOOGLE_SERVICE_ACCOUNT_KEY_FILE=<path to JSON>
   ```

Sheet columns (A–U): №, DateTime, Name, Phone, Email, Company, Budget (text), Budget (number), Currency, Message, Source, UTM Source, UTM Campaign, UTM Medium, AI Summary, Client Need, Urgency, Lead Type, Classification Reason, Next Step, Status.

---

## Telegram Setup

1. Create a bot via [@BotFather](https://t.me/BotFather).
2. Get `chat_id`: send a message to the bot → call `getUpdates`.
3. Set env vars:
   ```env
   TELEGRAM_BOT_TOKEN=<token>
   TELEGRAM_CHAT_ID=<chat_id>
   ```

Notification format:
```
🆕 Lead #5 — 🔥 HOT

👤 Yaroslav
📞 +380991234567
✉️ test@test.com
🏢 Company

💬 Automate the sales department.

✅ Call the client to clarify details.
```

Abandoned leads (tab closed) use `🔔` marker.

---

## Abandoned Lead Tracking

| Event | Behavior |
|---|---|
| Every 6s after contact entered | `POST /api/leads/draft` — silent, no Sheets/Telegram |
| Tab closed (`beforeunload`) | `sendBeacon` → Sheets (`incomplete`) + Telegram `🔔` |
| Form submitted | Full pipeline → Sheets (`submitted`) + Telegram `🆕` |

---

## Tests

```bash
# Backend (85% coverage)
backend/.venv/bin/python -m pytest backend/tests/ -v

# Frontend (29 tests)
npm test

# Lint
backend/.venv/bin/ruff check backend/
npm run lint
```

---

## Project Structure

```
src/                          # React form (Vite)
  features/lead-form/
    api/leadApi.js
    components/               # LeadForm, PhoneInput
    hooks/                    # useLeadForm, useLeadSession
    constants.js
    utils.js

backend/
  app/
    main.py                   # FastAPI app + GET /health
    config.py                 # Settings (pydantic-settings)
    schemas.py                # Pydantic models
    routers/leads.py          # POST /leads, POST /leads/draft
    services/lead_processing.py
    clients/                  # LiteLLMClient, GoogleSheetsClient, TelegramNotifier
    domain/                   # normalizer.py, classifier.py
    security.py               # X-API-Key auth
    ratelimit.py
  tests/                      # pytest + anyio
  pyproject.toml
  requirements.txt

examples/
  lead.payload.json
docs/
  integration.md
```

---

## Intentional MVP Scope

This is a focused Python/FastAPI monolith for a single business flow. Not implemented by design:

- PostgreSQL / Redis / Celery — unnecessary for MVP scale
- Complex auth — X-API-Key is sufficient
- Microservices — overengineering for one flow
- Admin panel — Google Sheets serves this role
- Retry queues — errors are logged, don't block response
- Docker / K8s — out of MVP scope

---

---

## 🇺🇦 Українська

**AI Lead Agent** — пайплайн обробки лідів з AI-аналізом.

React-форма приймає заявку → FastAPI миттєво повертає 202 → у фоні: LLM генерує summary та класифікує ліда (🔥/🌤/❄️) → результат пишеться в Google Sheets і надсилається в Telegram.

### Швидкий старт

```bash
cp .env.example .env  # заповніть ключі
npm install && npm run dev
uv pip install --python backend/.venv -r backend/requirements.txt
backend/.venv/bin/python -m uvicorn backend.app.main:app --reload --port 8000
```

### Ключові моменти

- `POST /leads` — приймає заявку, повертає 202 за ~20ms
- `POST /leads/draft` — автозбереження чернетки (без авторизації, beacon-сумісний)
- `GET /health` — перевірка стану сервісу
- Модель AI змінюється через `LITELLM_MODEL` у `.env` — підтримуються Cerebras, OpenAI, Anthropic, Google
- Брошені заявки фіксуються через `beforeunload` → Sheets + Telegram

---

## 🇷🇺 Русский

**AI Lead Agent** — пайплайн обработки лидов с AI-анализом.

React-форма принимает заявку → FastAPI мгновенно возвращает 202 → в фоне: LLM генерирует summary и классифицирует лида (🔥/🌤/❄️) → результат пишется в Google Sheets и отправляется в Telegram.

### Быстрый старт

```bash
cp .env.example .env  # заполните ключи
npm install && npm run dev
uv pip install --python backend/.venv -r backend/requirements.txt
backend/.venv/bin/python -m uvicorn backend.app.main:app --reload --port 8000
```

### Ключевые моменты

- `POST /leads` — принимает заявку, возвращает 202 за ~20ms
- `POST /leads/draft` — автосохранение черновика (без авторизации, beacon-совместимый)
- `GET /health` — проверка состояния сервиса
- Модель AI меняется через `LITELLM_MODEL` в `.env` — поддерживаются Cerebras, OpenAI, Anthropic, Google
- Брошенные заявки фиксируются через `beforeunload` → Sheets + Telegram
