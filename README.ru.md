# Gravity Smart Home — Lead Processing MVP

[![CI](https://github.com/yastman/ai-lead-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/yastman/ai-lead-agent/actions/workflows/ci.yml)

🌐 **Language / Мова / Язык:** [🇬🇧 English](README.md) · [🇺🇦 Українська](README.ua.md) · [🇷🇺 Русский](README.ru.md)

> **AI-first пайплайн обработки заявок** — форма на сайте → FastAPI → AI-классификация → Google Sheets + Telegram.

**Стек:** React 19 · FastAPI · Python 3.12 · LiteLLM (Cerebras GLM-4.7) · Google Sheets · Telegram Bot

---

## Быстрый старт (одна команда)

```bash
make dev
```

Откроет:
- **Форма:** http://localhost:5173
- **API docs:** http://localhost:8000/docs

---

## Все команды

| Команда | Что делает |
|---|---|
| `make dev` | Запуск backend + frontend |
| `make test` | Unit-тесты (backend + frontend) |
| `make test-e2e` | E2E тесты (реальные Google Sheets + Telegram) |
| `make test-all` | Все тесты |
| `make lint` | Линтеры |
| `make lint-fix` | Автофикс |
| `make clean` | Остановить серверы |

---

## Форма заявки

| Поле | Тип | Описание |
|---|---|---|
| Имя | text | Имя клиента |
| Телефон | phone | Телефон (E.164) |
| Тип объекта | select | квартира / дом / коммерция |
| Площадь | number | Площадь в м² |
| Что интересует | multi-select | Smart Home / Электрика / Энергонезависимость / Wireless |
| Комментарий | textarea | Свободный текст |

---

## AI-классификация

| Тип | Критерий | Следующий шаг |
|---|---|---|
| **Professional Smart Home** | Площадь ≥100м² + smart home или коммерция | Позвонить, уточнить стадию ремонта |
| **Wireless** | Площадь <100м² + wireless интерес | Предложить wireless-комплект |
| **Консультация** | Всё остальное | Позвонить для консультации |

---

## Google Sheets

11 колонок (A–K): Дата | Имя | Телефон | Тип объекта | Площадь | Запит | Комментарий | Тип решения | Следующий шаг | Статус | Менеджер

---

## Тесты

```bash
make test       # unit (113 backend + 29 frontend)
make test-e2e   # E2E (реальные Sheets + Telegram)
make test-all   # всё вместе
```
