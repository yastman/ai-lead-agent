# 🤖 AI Lead Agent

[![CI](https://github.com/yastman/ai-lead-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/yastman/ai-lead-agent/actions/workflows/ci.yml)

🌐 **Language / Мова / Язык:** [🇬🇧 English](README.md) · [🇺🇦 Українська](README.ua.md) · [🇷🇺 Русский](README.ru.md)

---

> **AI-first пайплайн обработки лидов** — React-форма → FastAPI → LLM-анализ → Google Sheets + Telegram, полностью асинхронно.

**Стек:** React 19 · FastAPI · Python 3.12 · LiteLLM (GLM / GPT / Claude / Gemini) · Google Sheets · Telegram Bot

```
React-форма → POST /leads → мгновенный ответ 202
                   ↓ BackgroundTasks (async)
         LLM summary + классификация
                   ↓
     Google Sheets ‖ Telegram  (параллельно)
```

---

## Возможности

- ⚡ **Неблокирующий** — ответ 202 за ~20ms, весь AI/IO выполняется в фоне
- 🧠 **AI-классификация** — LLM классифицирует лида как 🔥 HOT / 🌤 WARM / ❄️ COLD с объяснением
- 🔄 **Независимый от провайдера** — смена модели через одну переменную окружения (Cerebras, OpenAI, Anthropic, Google)
- 📊 **Google Sheets** — таблица лидов с 21 колонкой, авто-нумерация строк
- 📱 **Telegram** — мгновенное форматированное уведомление для каждого лида
- 🔔 **Брошенные заявки** — `beforeunload` beacon фиксирует незавершённые формы
- 🛡 **Безопасность** — X-API-Key авторизация, rate limiting, валидация входных данных, сканирование секретов в CI

---

## Технический стек

| Слой | Технология |
|---|---|
| UI | React 19 + Vite + Tailwind CSS + react-phone-input-2 |
| Backend | FastAPI + Python 3.12 + Pydantic v2 |
| AI | LiteLLM → Cerebras GLM-4.7 (или OpenAI / Claude / Gemini) |
| Хранение | Google Sheets API (21 колонка) |
| Уведомления | Telegram Bot API |
| Async | anyio + FastAPI BackgroundTasks |
| Наблюдаемость | structlog |
| Тесты | pytest + anyio (85% покрытие) · vitest (29 frontend-тестов) |
| CI | GitHub Actions · Ruff · mypy · pip-audit · Biome |

---

## Быстрый старт

### 1. Установка зависимостей

```bash
npm install

uv venv backend/.venv --python 3.12
uv pip install --python backend/.venv -r backend/requirements.txt
```

### 2. Настройка `.env`

```bash
cp .env.example .env
```

Минимальная конфигурация:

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

### 3. Запуск бэкенда

```bash
backend/.venv/bin/python -m uvicorn backend.app.main:app --reload --port 8000
```

### 4. Запуск фронтенда

```bash
npm run dev
```

Vite dev server: `http://localhost:5173`. Все `/api/*` запросы проксируются к FastAPI `:8000`.

---

## API

```bash
# Отправить лида
curl -X POST http://localhost:8000/leads \
  -H "Content-Type: application/json" \
  -H "X-API-Key: change-me" \
  -d @examples/lead.payload.json
```

Мгновенный ответ (~20ms):

```json
{
  "lead_id": "uuid",
  "status": "accepted",
  "message": "Lead accepted."
}
```

| Endpoint | Авторизация | Описание |
|---|---|---|
| `POST /leads` | X-API-Key | Отправить лида (полный пайплайн) |
| `POST /leads/draft` | нет | Автосохранение черновика (beacon-совместимый) |
| `GET /health` | нет | Проверка состояния сервиса |

---

## AI-классификация лидов

LLM возвращает структурированный JSON для каждого лида:

| Поле | Значения |
|---|---|
| `lead_type` | `hot` / `warm` / `cold` |
| `urgency` | `low` / `medium` / `high` |
| `summary` | описание задачи в одном предложении |
| `client_need` | 3-5 слов |
| `recommended_next_step` | действие для продаж |

Детерминированный fallback если LLM недоступен:

```
Нет контакта → COLD
Бюджет + сообщение > 20 символов → HOT
Сообщение > 20 символов → WARM
Иначе → COLD
```

---

## AI-модели

Задайте `LITELLM_MODEL` в формате `provider/model`:

| Провайдер | Значение |
|---|---|
| Cerebras (по умолчанию) | `cerebras/zai-glm-4.7` |
| OpenAI | `openai/gpt-4o-mini` |
| Anthropic | `anthropic/claude-3-haiku-20240307` |
| Google | `gemini/gemini-1.5-flash` |

---

## Настройка Google Sheets

1. Создайте проект в Google Cloud, включите **Sheets API**.
2. Создайте **Service Account**, скачайте JSON-ключ.
3. Откройте доступ к таблице для email сервисного аккаунта (Editor).
4. Задайте переменные окружения:
   ```env
   GOOGLE_SHEETS_SPREADSHEET_ID=<id из URL таблицы>
   GOOGLE_SERVICE_ACCOUNT_KEY_FILE=<путь к JSON>
   ```

Колонки таблицы (A–U): №, DateTime, Name, Phone, Email, Company, Budget (text), Budget (number), Currency, Message, Source, UTM Source, UTM Campaign, UTM Medium, AI Summary, Client Need, Urgency, Lead Type, Classification Reason, Next Step, Status.

---

## Настройка Telegram

1. Создайте бота через [@BotFather](https://t.me/BotFather).
2. Получите `chat_id`: отправьте сообщение боту → вызовите `getUpdates`.
3. Задайте переменные окружения:
   ```env
   TELEGRAM_BOT_TOKEN=<токен>
   TELEGRAM_CHAT_ID=<chat_id>
   ```

Формат уведомления:

```
🆕 Lead #5 — 🔥 HOT

👤 Yaroslav
📞 +380991234567
✉️ test@test.com
🏢 Company

💬 Автоматизировать отдел продаж.

✅ Позвонить клиенту для уточнения деталей.
```

---

## Отслеживание брошенных заявок

| Событие | Поведение |
|---|---|
| Каждые 6с после ввода контакта | `POST /api/leads/draft` — тихо, без Sheets/Telegram |
| Закрытие вкладки (`beforeunload`) | `sendBeacon` → Sheets (`incomplete`) + Telegram `🔔` |
| Отправка формы | Полный пайплайн → Sheets (`submitted`) + Telegram `🆕` |

---

## Тесты

```bash
# Backend (85% покрытие)
backend/.venv/bin/python -m pytest backend/tests/ -v

# Frontend (29 тестов)
npm test

# Линтинг
backend/.venv/bin/ruff check backend/
npm run lint
```

---

## Структура проекта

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
    config.py                 # Настройки (pydantic-settings)
    schemas.py                # Pydantic модели
    routers/leads.py          # POST /leads, POST /leads/draft
    services/lead_processing.py
    clients/                  # LiteLLMClient, GoogleSheetsClient, TelegramNotifier
    domain/                   # normalizer.py, classifier.py
    security.py               # X-API-Key авторизация
    ratelimit.py
  tests/                      # pytest + anyio
  pyproject.toml
  requirements.txt
```

---

## Scope MVP

Целенаправленный Python/FastAPI монолит для одного бизнес-флоу. Намеренно не реализовано:

- PostgreSQL / Redis / Celery — лишнее для масштаба MVP
- Микросервисы — overengineering для одного флоу
- Админ-панель — Google Sheets выполняет эту роль
- Docker / K8s — вне scope MVP
