# 🤖 AI Lead Agent

[![CI](https://github.com/yastman/ai-lead-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/yastman/ai-lead-agent/actions/workflows/ci.yml)

🌐 **Language / Мова / Язык:** [🇬🇧 English](README.md) · [🇺🇦 Українська](README.ua.md) · [🇷🇺 Русский](README.ru.md)

---

> **AI-first пайплайн обробки лідів** — React-форма → FastAPI → LLM-аналіз → Google Sheets + Telegram, повністю асинхронно.

**Стек:** React 19 · FastAPI · Python 3.12 · LiteLLM (GLM / GPT / Claude / Gemini) · Google Sheets · Telegram Bot

```
React-форма → POST /leads → миттєва відповідь 202
                   ↓ BackgroundTasks (async)
         LLM summary + класифікація
                   ↓
     Google Sheets ‖ Telegram  (паралельно)
```

---

## Можливості

- ⚡ **Неблокуючий** — відповідь 202 за ~20ms, весь AI/IO виконується у фоні
- 🧠 **AI-класифікація** — LLM класифікує ліда як 🔥 HOT / 🌤 WARM / ❄️ COLD з поясненням
- 🔄 **Незалежний від провайдера** — зміна моделі через одну змінну оточення (Cerebras, OpenAI, Anthropic, Google)
- 📊 **Google Sheets** — таблиця лідів з 21 колонкою, автонумерація рядків
- 📱 **Telegram** — миттєве форматоване повідомлення для кожного ліда
- 🔔 **Покинуті заявки** — `beforeunload` beacon фіксує незавершені форми
- 🛡 **Безпека** — X-API-Key авторизація, rate limiting, валідація вхідних даних, сканування секретів у CI

---

## Технічний стек

| Шар | Технологія |
|---|---|
| UI | React 19 + Vite + Tailwind CSS + react-phone-input-2 |
| Backend | FastAPI + Python 3.12 + Pydantic v2 |
| AI | LiteLLM → Cerebras GLM-4.7 (або OpenAI / Claude / Gemini) |
| Зберігання | Google Sheets API (21 колонка) |
| Сповіщення | Telegram Bot API |
| Async | anyio + FastAPI BackgroundTasks |
| Спостережуваність | structlog |
| Тести | pytest + anyio (85% покриття) · vitest (29 frontend-тестів) |
| CI | GitHub Actions · Ruff · mypy · pip-audit · Biome |

---

## Швидкий старт

### 1. Встановлення залежностей

```bash
npm install

uv venv backend/.venv --python 3.12
uv pip install --python backend/.venv -r backend/requirements.txt
```

### 2. Налаштування `.env`

```bash
cp .env.example .env
```

Мінімальна конфігурація:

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

### 3. Запуск бекенду

```bash
backend/.venv/bin/python -m uvicorn backend.app.main:app --reload --port 8000
```

### 4. Запуск фронтенду

```bash
npm run dev
```

Vite dev server: `http://localhost:5173`. Всі `/api/*` запити проксуються до FastAPI `:8000`.

---

## API

```bash
# Надіслати ліда
curl -X POST http://localhost:8000/leads \
  -H "Content-Type: application/json" \
  -H "X-API-Key: change-me" \
  -d @examples/lead.payload.json
```

Миттєва відповідь (~20ms):

```json
{
  "lead_id": "uuid",
  "status": "accepted",
  "message": "Lead accepted."
}
```

| Endpoint | Авторизація | Опис |
|---|---|---|
| `POST /leads` | X-API-Key | Надіслати ліда (повний пайплайн) |
| `POST /leads/draft` | немає | Автозбереження чернетки (beacon-сумісний) |
| `GET /health` | немає | Перевірка стану сервісу |

---

## AI-класифікація лідів

LLM повертає структурований JSON для кожного ліда:

| Поле | Значення |
|---|---|
| `lead_type` | `hot` / `warm` / `cold` |
| `urgency` | `low` / `medium` / `high` |
| `summary` | опис задачі в одному реченні |
| `client_need` | 3-5 слів |
| `recommended_next_step` | дія для продажів |

Детермінований fallback якщо LLM недоступний:

```
Немає контакту → COLD
Бюджет + повідомлення > 20 символів → HOT
Повідомлення > 20 символів → WARM
Інакше → COLD
```

---

## AI-моделі

Задайте `LITELLM_MODEL` у форматі `provider/model`:

| Провайдер | Значення |
|---|---|
| Cerebras (за замовчуванням) | `cerebras/zai-glm-4.7` |
| OpenAI | `openai/gpt-4o-mini` |
| Anthropic | `anthropic/claude-3-haiku-20240307` |
| Google | `gemini/gemini-1.5-flash` |

---

## Налаштування Google Sheets

1. Створіть проект у Google Cloud, увімкніть **Sheets API**.
2. Створіть **Service Account**, завантажте JSON-ключ.
3. Поділіться таблицею з email сервісного акаунту (Editor).
4. Задайте змінні оточення:
   ```env
   GOOGLE_SHEETS_SPREADSHEET_ID=<id з URL таблиці>
   GOOGLE_SERVICE_ACCOUNT_KEY_FILE=<шлях до JSON>
   ```

Колонки таблиці (A–U): №, DateTime, Name, Phone, Email, Company, Budget (text), Budget (number), Currency, Message, Source, UTM Source, UTM Campaign, UTM Medium, AI Summary, Client Need, Urgency, Lead Type, Classification Reason, Next Step, Status.

---

## Налаштування Telegram

1. Створіть бота через [@BotFather](https://t.me/BotFather).
2. Отримайте `chat_id`: надішліть повідомлення боту → викличте `getUpdates`.
3. Задайте змінні оточення:
   ```env
   TELEGRAM_BOT_TOKEN=<токен>
   TELEGRAM_CHAT_ID=<chat_id>
   ```

Формат повідомлення:

```
🆕 Lead #5 — 🔥 HOT

👤 Yaroslav
📞 +380991234567
✉️ test@test.com
🏢 Company

💬 Автоматизувати відділ продажів.

✅ Зателефонувати клієнту для уточнення деталей.
```

---

## Відстеження покинутих заявок

| Подія | Поведінка |
|---|---|
| Кожні 6с після введення контакту | `POST /api/leads/draft` — тихо, без Sheets/Telegram |
| Закриття вкладки (`beforeunload`) | `sendBeacon` → Sheets (`incomplete`) + Telegram `🔔` |
| Відправка форми | Повний пайплайн → Sheets (`submitted`) + Telegram `🆕` |

---

## Тести

```bash
# Backend (85% покриття)
backend/.venv/bin/python -m pytest backend/tests/ -v

# Frontend (29 тестів)
npm test

# Лінтинг
backend/.venv/bin/ruff check backend/
npm run lint
```

---

## Структура проекту

```
src/                          # React-форма (Vite)
  features/lead-form/
    api/leadApi.js
    components/               # LeadForm, PhoneInput
    hooks/                    # useLeadForm, useLeadSession
    constants.js
    utils.js

backend/
  app/
    main.py                   # FastAPI app + GET /health
    config.py                 # Налаштування (pydantic-settings)
    schemas.py                # Pydantic моделі
    routers/leads.py          # POST /leads, POST /leads/draft
    services/lead_processing.py
    clients/                  # LiteLLMClient, GoogleSheetsClient, TelegramNotifier
    domain/                   # normalizer.py, classifier.py
    security.py               # X-API-Key авторизація
    ratelimit.py
  tests/                      # pytest + anyio
  pyproject.toml
  requirements.txt
```

---

## Scope MVP

Цілеспрямований Python/FastAPI моноліт для одного бізнес-флоу. Навмисно не реалізовано:

- PostgreSQL / Redis / Celery — зайве для масштабу MVP
- Мікросервіси — overengineering для одного флоу
- Адмін-панель — Google Sheets виконує цю роль
- Docker / K8s — поза scope MVP
