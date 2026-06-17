# Шпаргалка для співбесіди: AI Lead Agent

## 1. Архітектура проєкту

**Project architecture (архітектура проєкту):** модульний моноліт.

**Як сказати:**
> Проєкт зроблений як модульний моноліт: frontend на React, backend на FastAPI. Форма збирає заявку, backend її валідує, запускає обробку, класифікує через LLM, записує в Google Sheets і відправляє повідомлення в Telegram.

**Pipeline (ланцюжок обробки):**

```text
React Form (форма)
  ↓
POST /api/leads (відправка заявки)
  ↓
FastAPI Backend (сервер)
  ↓
Pydantic Validation (валідація даних)
  ↓
LeadProcessingService (сервіс обробки ліда)
  ↓
LiteLLM Classification (AI-класифікація)
  ↓
Fallback Rules (резервні правила)
  ↓
Google Sheets + Telegram
```

---

## 2. Чому FastAPI?

**FastAPI (фреймворк для backend API):** обраний, бо проєкту потрібен швидкий JSON API.

**Головні причини:**

- **JSON API (API для JSON-запитів):** frontend легко відправляє заявку через POST.
- **Pydantic Validation (валідація через Pydantic):** backend перевіряє поля заявки.
- **Async support (асинхронність):** зручно працювати з LLM та зовнішніми API.
- **BackgroundTasks (фонові задачі):** користувач швидко отримує відповідь, а обробка йде у фоні.
- **Dependency Injection / Depends (впровадження залежностей):** зручно підключати API key, сервіси, налаштування.
- **Swagger Docs / /docs (автодокументація):** можна швидко тестувати endpoints.

**Як сказати:**
> Я обрав FastAPI, бо це зручний фреймворк для JSON API. Він дає Pydantic-валідацію, async-підтримку, BackgroundTasks, middleware, dependency injection і автоматичну документацію.

---

## 3. Чому LiteLLM?

**LiteLLM (адаптер для різних LLM-моделей):** обраний, щоб не привʼязуватися до однієї AI-моделі.

**Головні причини:**

- **Provider abstraction (абстракція над провайдерами):** можна змінити OpenAI / Anthropic / Cerebras / іншу модель.
- **Model config via env (модель через .env):** модель змінюється без переписування коду.
- **Async LLM call (асинхронний виклик LLM):** backend не блокується.
- **JSON response (відповідь у JSON):** модель повертає структуровану класифікацію.
- **Fallback (резервна логіка):** якщо LLM не працює, вмикаються звичайні правила.

**Як сказати:**
> LiteLLM я використав як adapter над LLM-провайдерами. Це дозволяє змінювати модель через конфіг, не переписуючи бізнес-логіку. Якщо LLM не відповіла або повернула поганий JSON, система не падає, а використовує fallback rules.

---

## 4. Як працює звичайна заявка

**Lead submission (відправка заявки):**

```text
1. Користувач заповнює React Form (форму).
2. Frontend збирає payload (дані заявки).
3. Frontend відправляє POST /api/leads.
4. FastAPI перевіряє X-API-Key (ключ доступу).
5. Pydantic перевіряє структуру JSON.
6. Backend генерує lead_id.
7. Backend повертає 202 Accepted (заявку прийнято).
8. Background task запускає обробку у фоні.
9. LeadProcessingService нормалізує дані.
10. LiteLLM класифікує заявку.
11. Якщо LLM впала — працюють fallback rules.
12. Результат записується в Google Sheets.
13. Telegram надсилає повідомлення менеджеру.
```

**Як сказати:**
> Endpoint швидко приймає заявку і повертає 202 Accepted, а вся важка логіка — LLM, Sheets і Telegram — виконується у background task.

---

## 5. Як реалізовані брошені заявки

**Abandoned leads / Draft leads (брошені або незавершені заявки):** це заявки, коли користувач почав вводити дані, але не натиснув “Надіслати”.

**Frontend логіка:**

- **localStorage (локальне сховище браузера):** форма зберігає чернетку.
- **session_id (ідентифікатор сесії):** допомагає звʼязати чернетку з користувачем.
- **Autosave (автозбереження):** якщо є телефон, frontend відправляє draft через кілька секунд.
- **beforeunload (подія закриття сторінки):** коли користувач закриває вкладку.
- **sendBeacon (надійна відправка при закритті сторінки):** використовується, бо звичайний fetch може не встигнути.

**Backend логіка:**

```text
POST /api/leads/draft
  ↓
якщо немає контакту → 204 No Content
  ↓
якщо контакт є → process_draft()
  ↓
Google Sheets status = “незавершена”
  ↓
Telegram повідомлення менеджеру
```

**Як сказати:**
> Брошені заявки реалізовані через draft pipeline. Frontend зберігає форму в localStorage, створює session_id і, якщо користувач ввів телефон, відправляє чернетку на /api/leads/draft. При закритті сторінки використовується sendBeacon. Backend, якщо контакт є, зберігає заявку в Google Sheets зі статусом “незавершена” і надсилає повідомлення в Telegram.

---

## 6. Що буде, якщо LLM не працює?

**LLM failure (помилка AI-моделі):** система не падає.

**Fallback rules (резервні правила):** звичайна rule-based класифікація без AI.

**Як сказати:**
> Якщо LLM недоступна або повертає невалідний JSON, система використовує deterministic fallback. Тобто є прості правила класифікації, і заявка все одно обробляється.

---

## 7. Що покращити в проєкті

**Production improvements (покращення для production):**

1. **Task Queue (черга задач):** замінити BackgroundTasks на Celery / RQ / Arq + Redis.
2. **PostgreSQL (основна база даних):** Google Sheets залишити як CRM-view, але дані зберігати в БД.
3. **Redis Rate Limit (ліміти через Redis):** замість in-memory rate limit.
4. **Retry Mechanism (повторні спроби):** retry для LLM, Telegram, Google Sheets.
5. **Dead Letter Queue (черга помилкових задач):** щоб не губити заявки при збоях.
6. **Sentry / Monitoring (моніторинг помилок):** бачити помилки в production.
7. **Metrics (метрики):** кількість заявок, помилки LLM, успішні Telegram-повідомлення.
8. **CAPTCHA / Turnstile (антиспам):** захист форми від ботів.
9. **Service split (розділення сервісів):** розбити великий LeadProcessingService на менші класи.
10. **Prompt versioning (версії prompt):** контролювати зміни AI-логіки.

**Як сказати:**
> Для MVP поточна архітектура нормальна. Для production я б додав queue з Redis, PostgreSQL, retry-механізм, Redis rate limit, Sentry, метрики й CAPTCHA. Також я б розділив LeadProcessingService на менші сервіси: normalizer, classifier, persistence і notification.

---

## 8. Дуже коротко для запамʼятовування

```text
Architecture (архітектура): React → FastAPI → LLM → Sheets + Telegram.
FastAPI (backend framework): JSON API, Pydantic, async, BackgroundTasks, /docs.
LiteLLM (LLM adapter): можна міняти модель, є JSON output, є fallback.
Abandoned Leads (брошені заявки): localStorage + session_id + autosave + sendBeacon + /api/leads/draft.
Fallback (резерв): якщо LLM впала, працюють rule-based правила.
Improvements (покращення): Redis queue, PostgreSQL, retry, monitoring, CAPTCHA, service split.
```
