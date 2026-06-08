# MVP обробки заявок з лендингу

React-форма + FastAPI backend: приймає заявку, генерує AI-summary, класифікує ліда, записує в Google Sheets, надсилає Telegram-сповіщення.

```
React форма → POST /leads → 202 миттєво
                ↓ BackgroundTasks
          AI summary (GLM-4.7)
                ↓
    Google Sheets ‖ Telegram (паралельно)
```

## Стек

| Шар | Технологія |
|---|---|
| UI | React 19 + Vite + Tailwind CSS + react-phone-input-2 |
| Backend | FastAPI + Python 3.12 + Pydantic v2 |
| AI | LiteLLM → Cerebras GLM-4.7 (або OpenAI / Claude / Gemini) |
| Persistence | Google Sheets (21 колонка) |
| Notifications | Telegram Bot API |
| Async | anyio + FastAPI BackgroundTasks |
| Logs | structlog |
| Tests | pytest + anyio (85% покриття) |

## Структура проєкту

```
src/                          # React форма (Vite)
  features/lead-form/
    api/leadApi.js            # fetch → /api/leads
    components/               # LeadForm, PhoneInput (react-phone-input-2)
    hooks/                    # useLeadForm, useLeadSession
    constants.js              # PHONE_COUNTRY (+380 UA)
    utils.js                  # buildE164Phone, isValidEmail

backend/
  app/
    main.py                   # FastAPI app factory + GET /health
    config.py                 # Settings (pydantic-settings, .env)
    schemas.py                # Pydantic моделі
    routers/leads.py          # POST /leads (202), POST /leads/draft
    services/lead_processing.py  # pipeline + BackgroundTasks
    clients/                  # LiteLLMClient, GoogleSheetsClient, TelegramNotifier
    domain/                   # normalizer.py, classifier.py
    security.py               # X-API-Key auth
    observability.py          # structlog
  tests/                      # 76 тестів, pytest + anyio
  pyproject.toml
  requirements.txt

examples/
  lead.payload.json           # тестовий payload
docs/
  integration.md              # архітектура, failure behavior
```

## Швидкий старт

### 1. Залежності

```bash
npm install

uv venv backend/.venv --python 3.12
uv pip install --python backend/.venv -r backend/requirements.txt
```

### 2. Налаштування `.env`

```bash
cp .env.example .env
```

Мінімальний `.env`:

```env
FORM_API_KEY=change-me
VITE_FORM_API_KEY=change-me
DEMO_MODE=false

LITELLM_MODEL=cerebras/zai-glm-4.7
CEREBRAS_API_KEY=your-key

GOOGLE_SHEETS_SPREADSHEET_ID=your-sheet-id
GOOGLE_SERVICE_ACCOUNT_KEY_FILE=path/to/service-account.json

TELEGRAM_BOT_TOKEN=your-token
TELEGRAM_CHAT_ID=your-chat-id
```

### 3. Запуск backend

```bash
backend/.venv/bin/python -m uvicorn backend.app.main:app --reload --port 8000
```

### 4. Запуск frontend

```bash
npm run dev
```

Vite: `http://localhost:5173`. Всі `/api/*` запити проксируються на FastAPI `:8000`.

## curl приклад

```bash
curl -X POST http://localhost:8000/leads \
  -H "Content-Type: application/json" \
  -H "X-API-Key: change-me" \
  -d @examples/lead.payload.json
```

Відповідь (миттєво, ~20ms):

```json
{
  "lead_id": "uuid",
  "status": "accepted",
  "message": "Заявку прийнято. Менеджер зв'яжеться з вами найближчим часом."
}
```

AI-summary, Google Sheets і Telegram виконуються у фоні після відповіді.

## Google Sheets

1. Створіть Google Cloud проєкт, увімкніть **Sheets API**.
2. Створіть **Service Account**, завантажте JSON-ключ.
3. Надайте доступ (Editor) до таблиці для email сервіс-акаунту.
4. Додайте в `.env`:
   ```env
   GOOGLE_SHEETS_SPREADSHEET_ID=<id з URL таблиці>
   GOOGLE_SERVICE_ACCOUNT_KEY_FILE=<шлях до JSON>
   ```

Таблиця заповнюється **21 колонкою** (`Leads!A:U`): №, Дата/час, Ім'я, Телефон, Email, Компанія, Бюджет (текст), Бюджет (число), Валюта, Повідомлення, Джерело, UTM Source, UTM Campaign, UTM Medium, AI Резюме, Потреба клієнта, Терміновість, Тип ліда, Причина класифікації, Наступний крок, Статус.

## Telegram

1. Створіть бота через [@BotFather](https://t.me/BotFather).
2. Отримайте `chat_id`: надішліть боту повідомлення → `getUpdates`.
3. Додайте в `.env`:
   ```env
   TELEGRAM_BOT_TOKEN=<token>
   TELEGRAM_CHAT_ID=<chat_id>
   ```

Формат повідомлення:
```
🆕 Заявка #5 — 🔥 ГАРЯЧИЙ

👤 Ярослав
📞 +380991234567
✉️ test@test.com
🏢 Компанія

💬 Автоматизація відділу продажів та прискорення обробки заявок.

✅ Зателефонувати клієнту для уточнення деталей.
```

Для **незавершених заявок** (закрив вкладку) — маркер `🔔 Незавершена заявка`.

## Моделі AI

`LITELLM_MODEL` у форматі `provider/model`:

| Провайдер | Значення |
|---|---|
| Cerebras (default) | `cerebras/zai-glm-4.7` |
| OpenAI | `openai/gpt-4o-mini` |
| Anthropic | `anthropic/claude-3-haiku-20240307` |
| Google | `gemini/gemini-1.5-flash` |

## Класифікація ліда

| Тип | Умова |
|---|---|
| 🔥 HOT | Конкретна потреба + контакт + бюджет |
| 🌤 WARM | Чітка потреба + контакт, без бюджету |
| ❄️ COLD | Загальний запит / немає контакту |

AI класифікує лід, детермінований fallback — якщо AI недоступний.

## Брошені заявки

- **autosave** (кожні 6 сек після введення контакту) — тихо, без Sheets/Telegram
- **beforeunload** (закрив вкладку) → Sheets зі статусом `незавершена` + Telegram `🔔`
- **submit** → Sheets `submitted` + Telegram `🆕`

## Auth

- `POST /leads` — потребує `X-API-Key` header = `FORM_API_KEY`
- `POST /leads/draft` — без авторизації (beacon-сумісний)
- `GET /health` — без авторизації

## Що не входить у MVP

Цей проєкт навмисно реалізований як невеликий Python/FastAPI monolith, бо задача MVP-орієнтована і має єдиний бізнес-флоу. Мета — тримати рішення простим для запуску, перегляду та розширення.

Не реалізовано навмисно:

- PostgreSQL / Redis / Celery — немає потреби для MVP
- Складна авторизація — достатньо `X-API-Key`
- Мікросервіси — overengineering для одного флоу
- Адмін-панель — Google Sheets виконує цю роль
- Retry/queue механізми — помилки логуються, не блокують відповідь
- Production infrastructure (Docker, K8s) — поза скоупом MVP

## Тести

```bash
# Backend (76 тестів, 85% покриття)
backend/.venv/bin/python -m pytest backend/tests/ -v

# Frontend (29 тестів)
npm test

# Lint
backend/.venv/bin/ruff check backend/
npm run lint
```

---

## Як це реалізовано

### Прийом заявки

**Файл:** `backend/app/routers/leads.py`

`POST /leads` приймає JSON, валідує через Pydantic і **миттєво** повертає `202 Accepted` з `lead_id`. Весь важкий pipeline запускається у фоні через FastAPI `BackgroundTasks` — користувач не чекає AI.

```
POST /leads → 202 (~20ms) → фон: AI + Sheets + Telegram
```

Сумісні маршрути `/api/leads` і `/api/leads/draft` дозволяють React-формі звертатись через Vite-проксі без змін.

---

### Нормалізація даних

**Файл:** `backend/app/domain/normalizer.py`

Перед AI і записом в таблицю всі поля нормалізуються:

| Поле | Що робить |
|---|---|
| `phone` | E.164: `0671234567` → `+380671234567` |
| `email` | lowercase + trim |
| `budget` | парсить `"3000 USD"` → `value=3000, currency=USD` |
| `source` | якщо порожнє → `"unknown"` |
| `name`, `message` | trim зайвих пробілів |

---

### AI-summary та класифікація ліда

**Файли:** `backend/app/clients/litellm_client.py`, `backend/app/services/lead_processing.py`

Використовується **LiteLLM SDK** з моделлю **GLM-4.7 через Cerebras** (`cerebras/zai-glm-4.7`). Виклик асинхронний (`acompletion`).

Промпт повертає JSON з полями:
- `summary` — 1 речення, суть задачі без "клієнт хоче"
- `client_need` — 3-5 слів
- `lead_type` — `hot` / `warm` / `cold`
- `urgency` — `low` / `medium` / `high`
- `classification_reason`, `recommended_next_step`

**Логіка класифікації** (`backend/app/domain/classifier.py`):

```
Нема контакту → COLD
Є бюджет + повідомлення > 20 символів → HOT
Є повідомлення > 20 символів → WARM
Інше → COLD
```

Якщо AI недоступний або повернув невалідний JSON — автоматично спрацьовує детермінований fallback.

---

### Запис у Google Sheets

**Файл:** `backend/app/clients/google_sheets_client.py`

Авторизація через **Service Account** (JSON-ключ). Таблиця заповнюється 18 колонками (A–R), перша колонка — автоматичний `№` (max існуючого + 1).

Sheets та Telegram запускаються **паралельно** через `anyio.create_task_group` — скорочує час фонового pipeline вдвічі.

---

### Telegram-сповіщення

**Файл:** `backend/app/clients/telegram_notifier.py`

Прямий HTTP POST до Telegram Bot API (без SDK), `parse_mode=HTML`. Формат компактний:

```
🆕 Заявка #5 — 🔥 ГАРЯЧИЙ

👤 Ярослав
📞 +380991234567
✉️ test@test.com

💬 Автоматизація відділу продажів.

✅ Зателефонувати клієнту для уточнення деталей.
```

Помилка Telegram **не блокує** обробку заявки — логується і ігнорується.

---

### Брошені заявки

**Файли:** `src/features/lead-form/hooks/useLeadForm.js`, `backend/app/services/lead_processing.py`

| Подія | Що відбувається |
|---|---|
| Кожні 6 сек після введення контакту | `POST /api/leads/draft` — тихо, без Sheets/Telegram |
| Закрив вкладку (`beforeunload`) | `navigator.sendBeacon` → Sheets (`незавершена`) + Telegram `🔔` |
| Натиснув "Надіслати" | Повний pipeline → Sheets (`submitted`) + Telegram `🆕` |

---

### Форма (Frontend)

**Файли:** `src/features/lead-form/`

- **react-phone-input-2** — маска номера, прапор 🇺🇦, +380
- Поля: Ім'я, Email, Телефон, Компанія, Бюджет, Повідомлення
- `source`, `utm_source`, `utm_campaign`, `utm_medium` — читаються з URL-параметрів автоматично
- Валідація: мінімум телефон або email, перевірка формату email
- Чернетка зберігається в `localStorage`

---

### Тести

**Підхід:** TDD — спочатку failing тест, потім реалізація.

| Файл | Що тестує |
|---|---|
| `test_normalizer.py` | нормалізація phone, email, budget, source |
| `test_classifier.py` | hot/warm/cold правила |
| `test_lead_processing.py` | happy path pipeline |
| `test_lead_processing_failures.py` | AI недоступний, Sheets помилка, Telegram помилка |
| `test_leads_api.py` | HTTP: 202, 401, 422, health, draft, compat routes |
| `test_draft_sheets.py` | beforeunload → Sheets + Telegram, autosave → тихо |
| `test_parallel_io.py` | Sheets + Telegram паралельно (~1s, не ~2s) |
| `test_background_tasks.py` | 202 миттєво, no AI fields in response |
| `test_coverage_gaps.py` | edge cases: пустий бюджет, local UA номер, помилки pipeline |

