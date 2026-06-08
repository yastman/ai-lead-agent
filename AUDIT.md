# Аудит проекта `mvp_for_goal_team`

Дата: 2026-06-08
Объём: backend (FastAPI), frontend (React/Vite), тесты, CI, документация.
Статус: **аудит + автофикс выполнены**. Ниже у каждой находки помечено `✅ FIXED` / `⚠️ BY DESIGN` / `ℹ️ NOTED`.

## Резюме (после исправлений)

| Слой | Статус |
|---|---|
| Чистая установка backend (`uv pip install -r requirements.txt`) | ✅ Проходит |
| Backend тесты | ✅ 76 passed |
| Frontend тесты | ✅ 29 passed |
| Ruff lint | ✅ All checks passed |
| Biome lint | ✅ No issues |

Главная проблема (неустановимый `requirements.txt`, ломавший CI) устранена. Проведён рефакторинг: убраны мёртвый код и дублирование пайплайна, добавлено сохранение структурированных данных, повышена устойчивость AI-клиента и безопасность.

Проверка внешних фактов: модель `cerebras/zai-glm-4.7` — реальная (подтверждено документацией Cerebras), ошибки нет.

---

## 🔴 Critical

### C-1. `requirements.txt` невозможно установить — ✅ FIXED
`litellm==1.83.10` жёстко пинит `pydantic==2.12.5` и `python-dotenv==1.0.1`, что конфликтовало с прямыми пинами `pydantic==2.11.7` / `python-dotenv==1.2.2`. Резолвер падал с `No solution found` → backend-job CI не доходил до линта/тестов.

**Исправление:** в `requirements.txt` подняты `pydantic==2.12.5` и `python-dotenv==1.0.1` под требования litellm. Чистая установка через `uv pip install -r requirements.txt` теперь проходит, все 76 тестов зелёные.

---

## 🟠 High

### H-1. Рассинхрон `pyproject.toml` ↔ `requirements.txt` — ✅ FIXED
Версии litellm (1.72.6/1.83.10), pytest (9.0.3/8.4.0), python-dotenv, google-auth различались между двумя источниками.

**Исправление:** `pyproject.toml` приведён к тем же версиям, что и `requirements.txt` (litellm 1.83.10, pydantic 2.12.5, python-dotenv 1.0.1, google-auth 2.53.0, pytest 8.4.0). Оба источника теперь согласованы.

### H-2. `docs/integration.md` устарел и противоречил коду — ✅ FIXED
Было: §7 описывал 19 колонок без `№`; §8 — `POST /leads → 200 LeadResponse`; §2/§3 — `litellm.completion()`.

**Исправление:** §7 переписан под фактические 21 колонку (`Leads!A:U`); §8 — `202 Accepted` + `LeadAcceptedResponse` (фон через BackgroundTasks); §2/§3 — `litellm.acompletion()`. README и `.env.example` приведены в соответствие.

---

## 🟡 Medium

### M-1. `normalize_budget`: запятая трактуется как десятичный разделитель — ⚠️ BY DESIGN (не менялось)
`"3,000 USD"` → `3.0`. **Однако** это намеренное поведение по европейской нотации: тест `test_comma_decimal` явно ожидает `"1500,50" → 1500.5`. Изменение сломало бы контракт.

**Решение:** код НЕ меняли. Остаётся латентная неоднозначность для US-формата (`"3,000"` = 3000). Рекомендация на будущее: явно зафиксировать локаль ввода на фронтенде или поддержать обе нотации с эвристикой «ровно 3 цифры после запятой = тысячи».

### M-2. Потеря данных: `budget_value` / `budget_currency` / `utm_medium` не сохранялись — ✅ FIXED
Поля вычислялись, но в Sheets писался только `budget_raw`, а `utm_medium` отбрасывался везде.

**Исправление:** строка Google Sheets расширена с 18 до **21 колонки** (`Leads!A:U`): добавлены `budget_value` (H), `budget_currency` (I), `utm_medium` (N). Обновлены submit- и draft-строки, дефолтный range в клиенте/конфиге/`.env.example`, тесты и документация. Бюджет теперь также выводится в Telegram-уведомлении.

### M-3. `response_format=json_object` поддерживается не всеми провайдерами — ✅ FIXED
Для anthropic/gemini параметр мог отвергаться → AI-summary молча не работал.

**Исправление:** `LiteLLMClient` теперь делает повторный вызов **без** `response_format`, если первый завершился ошибкой, и только потом уходит в детерминированный fallback.

---

## 🟢 Low / Nice-to-have

| ID | Находка | Статус |
|---|---|---|
| L-1 | Сравнение API-ключа не constant-time | ✅ FIXED — `secrets.compare_digest` |
| L-2 | `pytest-anyio==0.0.0` — пустой placeholder | ✅ FIXED — удалён (плагин даёт сам `anyio`) |
| L-3 | `range "Leads!A:S"` (19) при 18 значениях | ✅ FIXED — теперь `A:U` (21) и ровно 21 значение |
| L-4 | Docstring «19 cells» | ✅ FIXED — «21 cells» |
| L-6 | Нет CORS | ✅ FIXED — добавлен `CORSMiddleware` + настройка `CORS_ORIGINS` |
| L-8 | Несогласованность `.env.example`/README | ✅ FIXED — добавлены пояснения по DEMO_MODE и модели, range A:U |
| L-5 | Гонка при нумерации лидов (`get_next_row_number`) | ℹ️ NOTED — приемлемо для MVP, требует серверной блокировки/atomic append |
| L-7 | `react-phone-input-2` не обновляется с 2022 | ℹ️ NOTED — peerDeps допускают React 19, риск долгосрочный; альтернатива `react-phone-number-input` |

---

## 🧹 Мёртвый код / дубли / рефакторинг — ✅ FIXED

- **Дублирование пайплайна:** `process_lead` и `process_lead_background` содержали ~90% одинаковой логики. Выделен общий метод `_dispatch_io()`; `process_lead_background()` стал тонкой обёрткой над `process_lead()`, которая лишь гарантирует, что фон не падает.
- **Мёртвый метод:** удалён неиспользуемый алиас `_append_to_sheets()`.
- **Мёртвый код в Telegram:** убраны вызовы `_escape(...)`, результат которых отбрасывался (`budget_raw`, `source`, `utm_source`, `utm_campaign`, маппинг urgency). Заодно бюджет теперь реально отображается в сообщении.
- **Повторные импорты:** `import anyio` / `import functools` подняты на уровень модуля (были внутри методов по 2-3 раза).
- **Построение строк Sheets** вынесено в чистые статические методы `_build_submit_row` / `_build_draft_row`.

---

## Что проверено и работает корректно

- **Тесты backend:** `76 passed`; **frontend:** `29 passed`; **ruff** и **biome** — без замечаний (после всех правок).
- **Чистая установка** из обновлённого `requirements.txt` — проходит.
- **CI-триггер:** ветка по умолчанию `master` совпадает с триггерами в `ci.yml`.
- **Модель AI:** `cerebras/zai-glm-4.7` — существует.
- **E.164-нормализация телефона**, **graceful degradation** (Sheets/Telegram/AI), **исключение секретов** в `.gitignore` — корректны.

---

## Изменённые файлы

```
backend/requirements.txt
backend/pyproject.toml
backend/app/services/lead_processing.py
backend/app/clients/google_sheets_client.py
backend/app/clients/litellm_client.py
backend/app/clients/telegram_notifier.py
backend/app/security.py
backend/app/config.py
backend/app/main.py
backend/tests/conftest.py
backend/tests/test_lead_processing.py
docs/integration.md
.env.example
README.md
```


---

## Итерация 2 — hardening (доп. типы аудита)

Прогнаны новые проверки (`pip-audit`, `npm audit`, coverage, статическая типизация) и устранены найденные проблемы.

### Security — зависимости (CVE) — ✅ FIXED
`pip-audit` находил **18 уязвимостей в 4 пакетах**. Ключевое: вынужденный пин `python-dotenv==1.0.1`
(ради litellm 1.83.10) сам по себе содержал CVE. Решение — апгрейд набора:
`litellm 1.83.10 → 1.88.0` (больше не пинит dotenv жёстко), `python-dotenv 1.0.1 → 1.2.2`,
`fastapi 0.115.12 → 0.136.3` (`starlette → 1.2.1`), `pydantic → 2.13.4`, `aiohttp → 3.14.1`,
`pytest → 9.0.3`. После апгрейда: **`pip-audit` — No known vulnerabilities**, все тесты зелёные.
`npm audit` — 0 уязвимостей.

### Rate limiting (spam/DoS) — ✅ FIXED
Публичные эндпоинты `/leads` и `/leads/draft` (draft без авторизации) не были ограничены.
Добавлен `RateLimitMiddleware` (без новых зависимостей, fixed-window по IP), настройка
`RATE_LIMIT_PER_MINUTE` (по умолчанию 60, `0` отключает). Возврат `429` + `Retry-After`.

### Доступность (a11y) — ✅ FIXED
Поля формы имели только `placeholder`. Добавлены связанные `sr-only` `<label>` + `aria-invalid`/
`aria-describedby`, `aria-label` для телефона, `<label for>` для textarea.

### Типобезопасность (mypy) — ✅ FIXED
Раньше mypy не запускался. Исправлены 4 ошибки типов (errors.py/normalizer.py/leads.py/main.py),
добавлена секция `[tool.mypy]`. `mypy app` — без ошибок, добавлен в CI.

### CI hardening — ✅ FIXED
В backend-job добавлены шаги: `mypy`, `pip-audit -r requirements.txt`, и **coverage-gate**
(`pytest --cov --cov-fail-under=80`).

### Покрытие тестами — ✅ улучшено
Добавлены тесты на адаптеры (Telegram/LiteLLM/Google Sheets) и на rate-limit.
Покрытие backend выросло с **84% до 95%** (95 тестов). Пробелы в клиентах закрыты:
`litellm_client` 36% → 100%, `google_sheets_client` 39% → 88%, `telegram_notifier` 68% → 95%.

### i18n — ✅ частично
Русские строки UI переведены на украинский (`«Сообщение:»→«Повідомлення:»`,
`aria-label «Закрыть форму»→«Закрити форму»`, статусы черновика). Комментарии в коде не трогали.

### Осталось как RECOMMENDED (отдельный PR)
SRP-разбиение `useLeadForm`; уход от service-locator (`app.state`/`Depends`); ретраи с backoff для
Sheets/Telegram; атомарная нумерация лидов; вынос инлайн-стилей; метрики/трейсинг.
