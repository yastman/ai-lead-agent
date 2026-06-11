# Gravity Smart Home — Lead Processing MVP

[![CI](https://github.com/yastman/ai-lead-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/yastman/ai-lead-agent/actions/workflows/ci.yml)

> **AI-first пайплайн обробки заявок** — форма на сайті → FastAPI → AI-класифікація → Google Sheets + Telegram.

**Стек:** React 19 · FastAPI · Python 3.12 · LiteLLM (Cerebras GLM-4.7) · Google Sheets · Telegram Bot

```
Форма Gravity → POST /leads → миттєва відповідь 202
                   ↓ BackgroundTasks (async)
         AI: professional / wireless / консультація
                   ↓
     Google Sheets ‖ Telegram  (паралельно)
```

---

## Швидкий старт (одна команда)

```bash
make dev
```

Відкриє:
- **Форма:** http://localhost:5173
- **API docs:** http://localhost:8000/docs

---

## Всі команди

| Команда | Що робить |
|---|---|
| `make dev` | Запуск backend + frontend |
| `make test` | Unit-тести (backend + frontend) |
| `make test-e2e` | E2E тести (реальні Google Sheets + Telegram) |
| `make test-all` | Всі тести |
| `make lint` | Лінтери |
| `make lint-fix` | Автофікс лінтерів |
| `make clean` | Зупинити сервери |
| `make kill` | Вбити порти 8000/5173 |

---

## Форма заявки

| Поле | Тип | Опис |
|---|---|---|
| Ім'я | text | Ім'я клієнта |
| Телефон | phone | Телефон (E.164) |
| Тип об'єкта | select | квартира / будинок / комерція |
| Площа | number | Площа в м² |
| Що цікавить | multi-select | Smart Home / Електрика / Енергонезалежність / Wireless |
| Коментар | textarea | Вільний текст |

---

## AI-класифікація

LLM аналізує заявку та визначає тип рішення:

| Тип | Критерій | Наступний крок |
|---|---|---|
| **Professional Smart Home** | Площа ≥100м² + smart home або комерція | Зателефонувати, уточнити стадію ремонту та попросити план |
| **Wireless** | Площа <100м² + wireless інтерес | Запропонувати wireless-комплект, уточнити кількість кімнат |
| **Консультація** | Все інше або мало даних | Зателефонувати для консультації |

Fallback якщо AI недоступний — детерміновані правила на основі площі та інтересів.

---

## Повідомлення в Telegram

```
🆕 Заявка Gravity #5

🔥 Professional Smart Home

👤 Олександр
📞 +380671234567
🏠 Квартира — 120 м²
🎯 Smart Home + Електрика

💬 Автоматизація освітлення та клімату у квартирі 120 м².

✅ Зателефонувати, уточнити стадію ремонту та попросити план об'єкта.
```

---

## Google Sheets

11 колонок (A–K):

| # | Колонка |
|---|---|
| 1 | Дата |
| 2 | Ім'я |
| 3 | Телефон |
| 4 | Тип об'єкта |
| 5 | Площа (м²) |
| 6 | Запит |
| 7 | Коментар |
| 8 | Тип рішення |
| 9 | Наступний крок |
| 10 | Статус |
| 11 | Менеджер |

---

## API

```bash
curl -X POST http://localhost:8000/leads \
  -H "Content-Type: application/json" \
  -H "X-API-Key: change-me" \
  -d @examples/lead.payload.json
```

| Endpoint | Авторизація | Опис |
|---|---|---|
| `POST /leads` | X-API-Key | Надіслати ліда |
| `POST /leads/draft` | немає | Автозбереження чернетки |
| `GET /health` | немає | Перевірка стану |

---

## Налаштування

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

1. Створіть проект у Google Cloud, увімкніть **Sheets API**.
2. Створіть **Service Account**, завантажте JSON-ключ.
3. Поділіться таблицею з email сервісного акаунту (Editor).

### Telegram

1. Створіть бота через [@BotFather](https://t.me/BotFather).
2. Отримайте `chat_id`: надішліть повідомлення боту → `getUpdates`.

---

## Тести

```bash
make test       # unit (113 backend + 29 frontend)
make test-e2e   # E2E (реальні Sheets + Telegram)
make test-all   # все разом
```

---

## Структура проекту

```
├── Makefile                        # Команди запуску
├── package.json                    # npm + concurrently
├── .env                            # Змінні оточення
├── src/                            # React-форма (Vite)
│   └── features/lead-form/
│       ├── components/             # LeadForm, ObjectTypeSelect, AreaInput, InterestSelect
│       ├── hooks/                  # useLeadForm, useLeadSession
│       └── api/leadApi.js
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI app
│   │   ├── schemas.py              # Pydantic моделі
│   │   ├── services/lead_processing.py  # Оркестрація пайплайну
│   │   ├── clients/                # LiteLLM, GoogleSheets, Telegram
│   │   └── domain/                 # normalizer, classifier
│   └── tests/
│       ├── test_*.py               # Unit-тести (113)
│       └── test_e2e.py             # E2E тести (5)
└── examples/lead.payload.json      # Приклад заявки
```

---

## Scope MVP

Навмисно не реалізовано:

- PostgreSQL / Redis / Celery
- Мікросервіси
- Адмін-панель (Google Sheets замість)
- Docker / K8s
