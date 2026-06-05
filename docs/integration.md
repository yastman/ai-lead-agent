# Интеграция формы с amoCRM и Telegram

## 1. Общая архитектура

- **Форма (React/Vite)** отправляет `POST` на сервер (`/api/form`).
- **Сервер** валидирует данные, сохраняет их в БД (таблица `form_submissions`) и кладёт задачу в очередь (`pending_integrations`).
- **Интеграционный воркер** обрабатывает очередь: берет заявку, создаёт сделку в amoCRM, отправляет уведомление в Telegram, помечает заявку выполненной.
- **Повторы и логи** обязательны, чтобы исключить потерю данных при сбоях внешних API.

```
Form -> Backend API -> DB -> Queue -> {amoCRM API, Telegram Bot}
```

## 2. Схема хранения данных

`form_submissions`

| поле                | тип       | описание                              |
| ------------------- | --------- | ------------------------------------- |
| `id`                | UUID/INT  | первичный ключ                        |
| `name`              | TEXT      | ФИО                                   |
| `phone`             | TEXT      | телефон                               |
| `email`             | TEXT      | e-mail                                |
| `message`           | TEXT      | сообщение клиента                     |
| `contact_method`    | TEXT      | `phone`, `whatsapp`, `telegram`       |
| `status`            | TEXT      | `pending`, `synced`, `error`          |
| `amocrm_lead_id`    | BIGINT    | ID сделки после синхронизации         |
| `amocrm_contact_id` | BIGINT    | ID контакта (если создаём контакт)    |
| `error_message`     | TEXT      | текст ошибки при неудачной интеграции |
| `created_at`        | TIMESTAMP | дата поступления                      |
| `updated_at`        | TIMESTAMP | обновление                            |

`integration_tokens`

| поле            | описание                      |
| --------------- | ----------------------------- |
| `provider`      | `amocrm`                      |
| `access_token`  | актуальный токен amoCRM       |
| `refresh_token` | refresh токен                 |
| `expires_at`    | время истечения access токена |

## 3. Endpoint формы (пример для Node/Express)

```js
app.post("/api/form", async (req, res) => {
  const { name, phone, email, message, contactMethod } = req.body;

  // 1. Валидация
  // 2. INSERT в form_submissions (status='pending')
  // 3. Добавление записи в очередь (BullMQ/RabbitMQ или простая таблица)

  res.status(202).json({ ok: true });
});
```

Воркер периодически читает записи `status='pending'`, обрабатывает интеграции и выставляет `status='synced'` или `status='error'`.

## 4. Подготовка amoCRM API

1. Зайти в аккаунт amoCRM → **Настройки → API и интеграции → Собственные интеграции**.
2. Нажать «Добавить интеграцию» и заполнить форму:
   - **Ссылка для перенаправления** — если нет собственного OAuth-сервера, укажите любой валидный URL (например, `https://google.com`). Для продакшн-решения здесь должен быть адрес вашего обработчика, который примет `code`.
   - **Предоставить доступ** → включить пункт «Все», чтобы токен имел права чтения/записи во всех разделах CRM.
   - **Название интеграции** — любое удобное (например, «Лид-форма сайта»).
   - **Описание** — произвольное («Интеграция формы с amoCRM»).
   - Остальные чекбоксы («Контроль дублей», «Множественные источники») для получения ключей не обязательны.
   - Сохранить настройки (кнопка в правом верхнем углу).
3. В списке установленных интеграций найти только что созданную, открыть её снова. Появится вкладка **Ключи и доступы**, где доступны `Client ID`, `Client Secret`, `Integration ID` и кнопка «Получить код»/«Получить токен».
4. Получить `client_id`, `client_secret`, `redirect_uri`, `integration_id`. Запомнить домен вида `{subdomain}.amocrm.ru`.
5. Выполнить OAuth 2.0:
   - Сформировать ссылку авторизации: `https://{subdomain}.amocrm.ru/oauth?client_id=XXX&state=abc&mode=post_message&redirect_uri=...&response_type=code`.
   - Авторизоваться под админом аккаунта, дать права интеграции. В `redirect_uri` придёт `code`.
   - Обменять `code` на токены:
     ```bash
     curl -X POST "https://{subdomain}.amocrm.ru/oauth2/access_token" \
       -H "Content-Type: application/json" \
       -d '{
         "client_id": "xxx",
         "client_secret": "yyy",
         "grant_type": "authorization_code",
         "code": "zzz",
         "redirect_uri": "https://example.com/oauth/amocrm"
       }'
     ```
   - Ответ содержит `access_token`, `refresh_token`, `expires_in`. Сохранить в `integration_tokens`.
6. Обновление токена:
   ```bash
   curl -X POST "https://{subdomain}.amocrm.ru/oauth2/access_token" \
     -H "Content-Type: application/json" \
     -d '{
       "client_id": "xxx",
       "client_secret": "yyy",
       "grant_type": "refresh_token",
       "refresh_token": "stored-refresh",
       "redirect_uri": "https://example.com/oauth/amocrm"
     }'
   ```
   Обновлять заранее (за 5–10 минут до `expires_at`) и хранить актуальную пару токенов и время истечения.

## 5. Создание сделки в amoCRM

### Вариант A: только сделка

`POST https://{subdomain}.amocrm.ru/api/v4/leads`

```json
[
  {
    "name": "Заявка с лендинга",
    "price": 0,
    "pipeline_id": 1234567,
    "status_id": 23456789,
    "responsible_user_id": 1111111,
    "custom_fields_values": [
      { "field_code": "UTM_SOURCE", "values": [{ "value": "landing" }] },
      { "field_code": "UTM_MEDIUM", "values": [{ "value": "form" }] }
    ]
  }
]
```

### Вариант B: сделка + контакт (рекомендуется)

`POST https://{subdomain}.amocrm.ru/api/v4/leads/complex`

```json
[
  {
    "name": "Лид с сайта",
    "_embedded": {
      "contacts": [
        {
          "first_name": "Иван",
          "custom_fields_values": [
            {
              "field_code": "PHONE",
              "values": [{ "value": "+79998887766", "enum_code": "WORK" }]
            },
            {
              "field_code": "EMAIL",
              "values": [{ "value": "user@mail.com", "enum_code": "WORK" }]
            }
          ]
        }
      ]
    },
    "custom_fields_values": [
      { "field_id": 55555, "values": [{ "value": "Текст сообщения клиента" }] }
    ]
  }
]
```

**Заголовки**: `Authorization: Bearer <access_token>`, `Content-Type: application/json`.

Пайплайны и статусы можно получить через `GET https://{subdomain}.amocrm.ru/api/v4/leads/pipelines`. Список доп. полей — `GET /api/v4/leads/custom_fields`, контактные поля — `GET /api/v4/contacts/custom_fields`. Коды телефонов/email — `enum_code` (`WORK`, `MOBILE` и т.д.).

При успешном ответе воркер сохраняет `lead.id` и `contact.id` в БД и фиксирует `status='synced'`.

## 6. Отправка в Telegram

1. Создать бота через [BotFather](https://t.me/BotFather), получить `token`.
2. Узнать `chat_id` (например, написать боту @userinfobot).
3. Отправка после успешного создания сделки:
   ```bash
   curl -X POST "https://api.telegram.org/bot<token>/sendMessage" \
     -H "Content-Type: application/json" \
     -d '{
       "chat_id": 123456789,
       "text": "Новая заявка: Иван, +7 999 888-77-66, Комментарий: ..."
     }'
   ```
4. Обработать ошибки Telegram (например, слишком частые сообщения) и повторить попытку.

## 7. Очередь и повторные попытки

- Воркер должен ограничивать количество попыток (например, 5) с экспоненциальной задержкой.
- При 401 от Kommo — обновить токен и повторить запрос.
- При сетевых ошибках — логировать и оставить заявку в `pending`.
- Для каждого шага хранить лог (таблица `integration_logs` или внешняя система).

## 8. Вебхуки amoCRM (опционально)

Для синхронных обновлений статусов можно включить вебхуки amoCRM:

1. В настройках аккаунта → **Интеграции → Вебхуки** добавить URL.
2. При изменении сделки/контакта amoCRM отправит POST с JSON/формой (`leads[status][0][id]=...`). Обработчик должен сверять IP/подпись, парсить данные и обновлять локальную БД.
3. Так можно синхронизировать статусы сделок или запускать follow-up действия.

## 9. Чек-лист внедрения

1. Настроить сервер (Node/PHP/Python) с HTTPS.
2. Подготовить базу и миграции (`form_submissions`, `integration_tokens`).
3. Реализовать endpoint формы и очередь интеграций.
4. Завести интеграцию в amoCRM, выполнить OAuth и сохранить токены.
5. Настроить воркер: создание сделок (`/leads/complex`), обновление токенов, логирование.
6. Подключить Telegram-уведомления.
7. Протестировать end-to-end: тестовая форма → запись в БД → сделка в amoCRM → сообщение в Telegram.
8. Настроить мониторинг (алерты при `status='error'`).

## 10. Встроенный backend-прокси для демонстрации

В проект добавлен небольшой сервер на Express (`server/index.js` как entrypoint, `server/app.js` и `server/modules/leads/*` как доменный модуль), который принимает запросы от React-формы и сам обращается к amoCRM. Что важно:

- Эндпоинты:
  - `POST /api/leads` — отправка полноценной заявки (когда пользователь нажал кнопку).
  - `POST /api/leads/draft` — сохранение «брошенной» заявки (автосохранение или `beforeunload`).
- Конфигурация задаётся переменными окружения (`AMO_BASE_URL`, `AMO_TOKEN`, `AMO_RESPONSIBLE_ID`). Перед публикацией используйте `.env` с актуальным amoCRM-доменом и токеном.
- Для разработки запусти сразу frontend и backend: `npm run dev:all`. Vite проксирует все `/api/*` на локальный Express (порт 4000), поэтому браузер не знает про токен.

## 11. Брошенные заявки (автосохранение)

Модуль `src/features/lead-form` автоматически сохраняет заполненные поля и передаёт их в amoCRM, даже если пользователь не нажал «Отправить»:

- **LocalStorage** — форма сохраняет каждое изменение и восстанавливает черновик при повторном заходе.
- **Автосохранение** — если пользователь ввёл телефон или email и прекратил набор, через ~6 секунд срабатывает `sendDraftLead('autosave')`. На бекенде создаётся сделка с тегом «Брошенная заявка» и заметкой, где явно указано, какие поля были заполнены, а какие «не указано».
- **beforeunload** — при закрытии вкладки отправляется `navigator.sendBeacon` на `/api/leads/draft` с reason=`beforeunload`, чтобы зафиксировать уход пользователя.
- **Полноправная заявка** — при нажатии кнопки данные уходят на `/api/leads`, черновик очищается (localStorage, кэш подписи). На сервере создаётся обычная сделка с тегом «Лид с формы».
- **Связывание сессий** — фронтенд генерирует `sessionId` и сохраняет выданный `leadId`. Сервер хранит соответствие и при следующих автосохранениях обновляет существующую сделку, а не создаёт новую. После финальной отправки связка сбрасывается.
- **Автотест** — команда `npm run test:flow` поднимает прокси, отправляет черновик и финальную заявку, показывая в консоли ответы amoCRM. Удобно для быстрой демонстрации без ручного ввода.

Такой сценарий удобно показать заказчику:

1. Начать заполнять форму, намеренно не жать «Отправить» → в amoCRM появится сделка «Брошенная заявка» с заметкой «пользователь не нажал кнопку».
2. Вернуться на сайт, увидеть, что поля запомнились. Нажать «Отправить» → появится полноценная сделка, черновик исчезнет.

> ⚠️ Все токены в репозитории предназначены только для демонстрации. Перед деплоем вынеси их в `.env`, удали из истории и сгенерируй новые в amoCRM.
