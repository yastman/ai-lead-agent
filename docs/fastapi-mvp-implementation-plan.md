# FastAPI Python Monolith MVP Implementation Plan

## Summary

Convert the project into a focused MVP lead-processing product:

```text
React lead form
  -> FastAPI Python monolith
  -> validation + normalization
  -> LiteLLM summary/classification
  -> Google Sheets append
  -> Telegram notification
  -> structured logs
```

The current React form stays as the UI client. amoCRM and the Express backend are removed completely. Node/Vite remains only for frontend development and build tooling.

The implementation must follow TDD: write failing tests first, verify they fail for the expected reason, then implement the minimum code needed to pass.

## Audit (repo verification, 2026-06-05)

The plan was audited against the actual repo state. Results:

Verified correct (no change needed):

- Express + amoCRM backend present under `server/**` (`app.js`, `index.js`, `index.test.js`, `config/env.js`, `modules/leads/{amocrm.client,lead.service,lead.routes,session-store,constants}.js`). Removal checklist is accurate.
- Frontend read sites are exactly as described: `useLeadForm.handleSubmit` reads `result.leadId`; `useLeadForm.sendDraft` reads `result.leadId`/`result.sessionId`; `useLeadSession.applySessionUpdate` reads `incoming.sessionId`/`incoming.leadId`. `leadApi.js` only checks the HTTP `response.ok` — there is no `result.ok` body read on the client.
- BUG-02 confirmed: `PhoneInput.jsx` renders a static `+380` label; `buildPayload` spreads `...formData`, so only the raw typed digits are sent.
- BUG-08 confirmed: the autosave effect persists only `{ formData, contactMethod }`; `requestPurpose` is hardcoded to `'consultation'` and is never restored from the draft.
- BUG-11 confirmed: the user-facing `debugInfo` `<pre>` lives in `FormStatus.jsx` (rendered from `useLeadForm.reportDebug`) — not gated by `import.meta.env.DEV`.
- Success copy "Заявка отправлена в amoCRM" lives in `useLeadForm.handleSubmit`.
- Express `/leads/draft` (with contact) answers `202` with `{ status, leadId, sessionId }`; `/leads` returns `{ ok: true, leadId }`; empty draft → `204`.
- `vite.config.js` proxies `/api` → `http://localhost:4000`; `leadApi.js` posts to relative `/api/leads` and `/api/leads/draft`.
- `package.json` has scripts `server`, `dev:all`, `test:flow` and deps `express`, `node-fetch`, `concurrently`, `dotenv` (the last three become unused once `server/**`, `scripts/test-flow.js`, and the Express mock are removed; `dotenv` is only used by `server/config/env.js`).
- TZ §10 = 19 columns (created_at … status) → `Leads!A:S` is correct.
- Swarm preflight gate `sdk-fastapi-integrations` is `kind: advisory` in `logs/SWARM_PLAN.fastapi-mvp.md` with `blocked_workers: backend-pipeline, frontend-client, docs-config`; its report `logs/PREFLIGHT.sdk-fastapi-integrations.md` is indeed missing from `logs/`.

Corrections / gaps the plan missed (now folded into the sections below):

1. **Test setup teardown breaks jsdom matchers.** `test/setup/vitest.setup.js` does two things: it boots the fake Express mock *and* runs `import '@testing-library/jest-dom/vitest'`. `vitest.config.js` points `setupFiles` at it. If you delete the file outright, the React tests lose `toBeInTheDocument()` and friends. Keep a trimmed setup file that retains the `@testing-library/jest-dom/vitest` import (drop only the Express mock), and keep `vitest.config.js` pointing at it. See the updated Removal Checklist.
2. **Test file path.** The frontend test is `src/features/lead-form/__tests__/LeadForm.test.jsx` (imports `App`), not a top-level `LeadForm.test.jsx`. It currently asserts only rendering / purpose chips / contact methods / empty-contact validation — no amoCRM copy assertion, so add a new one.
3. **Phone prefix should not be hardcoded to `+380` in the fix.** The fix should concatenate *whatever dial-code prefix the UI shows* with the typed digits, because BUG-05 (and the "Болгарский дом" brand) wants `+359`, while the TZ sample payload only happens to use a Ukrainian `+380` number as illustrative data. Treat the TZ `+380` as sample data, not a product requirement. Resolved in Decisions Of Record (prefix `+359`).
4. **AI provider framing divergence.** The intake/plan/preflight swarm prompts (`logs/INTAKE.*`, `swarm-prompts/preflight-*`) frame the AI step as the **OpenAI Responses API**. This plan deliberately uses **LiteLLM** (`litellm.completion`, OpenAI-shaped output) per TZ §3 ("OpenAI / Claude / Gemini") and the assumptions section. This is an intentional decision, not an oversight — noted here so the divergence from the swarm prompts is explicit.

## Target Structure

```text
backend/
  app/
    main.py            # FastAPI app factory + GET /health
    config.py
    schemas.py

    routers/
      leads.py

    services/
      lead_processing.py

    clients/
      litellm_client.py
      google_sheets_client.py
      telegram_notifier.py

    domain/
      normalizer.py
      classifier.py

    observability.py
    security.py
    errors.py

  tests/
    conftest.py        # shared fixtures + fake clients (LiteLLM/Sheets/Telegram)
    test_normalizer.py
    test_classifier.py
    test_lead_processing.py
    test_lead_processing_failures.py
    test_leads_api.py

  requirements.txt     # pinned Python deps (or pyproject.toml)
  .env.example         # backend env sample (see Recommended environment)

examples/
  lead.payload.json    # sample test payload (mirrors TZ §6)
```

Do not create a file named `logging.py`; use `observability.py` or `logging_config.py` to avoid conflicts with Python's standard `logging` module.

`GET /health` lives in `main.py` (no auth, no API key) and returns a minimal `{"status": "ok"}` for liveness checks.

## Key Changes

- Add a FastAPI backend with:
  - `GET /health` (no auth)
  - `POST /leads`
  - `POST /leads/draft`
  - compatibility routes `/api/leads` and `/api/leads/draft` so the existing React form and Vite proxy keep working without client path changes.
- Add `FORM_API_KEY` / `X-API-Key` protection for lead endpoints.
  - `GET /health` must stay unauthenticated.
  - `POST /leads/draft` runs in part via `navigator.sendBeacon` (the `beforeunload` path), which **cannot send custom headers**. Decision of record: option 1 — exempt `/leads/draft` from the API-key requirement (it is low-value draft data), optionally rate-limited. (Rejected alternatives, for context: passing the key via query param/body for the beacon path, or switching `beforeunload` to `fetch(..., { keepalive: true })` with the header, which is less reliable on tab close.)
  - Net: protect `/leads` with `X-API-Key`, leave `/leads/draft` open (optionally rate-limited).
- Implement the main pipeline in `LeadProcessingService`:
  - validate input with Pydantic;
  - normalize phone, email, name, message, budget, source, and UTM fields;
  - generate `lead_id`, `request_id`, and `created_at`;
  - call LiteLLM for AI summary/classification;
  - validate LLM output with Pydantic;
  - fallback to deterministic summary/classification if AI fails or returns invalid JSON;
  - append a row to Google Sheets;
  - send Telegram notification;
  - return a structured response.
- Define and freeze the JSON response contract (see Response Contract below) so the React client keeps working.
- Keep external dependencies behind explicit clients:
  - `LiteLLMClient`
  - `GoogleSheetsClient`
  - `TelegramNotifier`
- Remove amoCRM code, env vars, docs, tests, and scripts (see Removal Checklist below).
- Keep the React form, but:
  - build the full E.164 phone before sending: fix the `PhoneInput.jsx` label to the brand's `+359` (`task.md` BUG-05) and concatenate that prefix with the digits the user typed (today only the raw user input is sent — `task.md` BUG-02), and normalize server-side. Do not hardcode the prefix in the payload builder — read it from the same source as the UI label;
  - remove amoCRM success/error copy (the `useLeadForm.handleSubmit` success message still says "Заявка отправлена в amoCRM"; note `src/features/lead-form/__tests__/LeadForm.test.jsx` does **not** currently assert this copy, so add a new test rather than editing a non-existent assertion);
  - dev-gate the user-facing debug output (`reportDebug` / `debugInfo` `<pre>` in `FormStatus.jsx`) behind `import.meta.env.DEV` (`task.md` BUG-11);
  - preserve draft/abandoned lead behavior (autosave + `beforeunload` beacon);
  - persist `requestPurpose` into the localStorage draft (today only `formData` + `contactMethod` are saved — `task.md` BUG-08);
  - read the response using the agreed field names (see Response Contract).

## Response Contract

The React client currently reads camelCase fields. The actual read sites are:

- `useLeadForm.handleSubmit` reads `result.leadId`;
- `useLeadForm.sendDraft` reads `result.leadId` and `result.sessionId`;
- `useLeadSession.applySessionUpdate` reads `incoming.sessionId` and `incoming.leadId`.

(There is no `result.ok` read anywhere; `leadApi.js` only checks the HTTP `response.ok`. Do not introduce an `ok` body field expecting the client to read it.) The TZ describes snake_case fields (`lead_id`, `request_id`). Decision of record: the wire format is **snake_case** (Pythonic, matches TZ); update the three frontend read sites above to snake_case, covered by a frontend test.

- `POST /leads` (and `/api/leads`) response includes at least:
  - `lead_id`, `request_id`, `summary`, `lead_type`, `recommended_next_step`, plus a success indicator.
- `POST /leads/draft` (and `/api/leads/draft`):
  - `204 No Content` when no contact is present;
  - otherwise a `202 Accepted` draft acknowledgement carrying the `lead_id` / session identifier the client needs to keep its session mapping stable. (`202` keeps the current Express behavior; the client only reads `leadId`/`sessionId` from the body, so the snake_case rename applies here too: `lead_id` / `session_id`.)
- Keep the existing status-code behavior the frontend relies on: `400/422` validation, `204` empty draft.

## Frontend Wiring (Vite proxy / base URL)

`src/features/lead-form/api/leadApi.js` posts to relative paths (`/api/leads`, `/api/leads/draft`) and relies on the Vite proxy. `vite.config.js` currently proxies `/api` to `http://localhost:4000` (the old Express port). FastAPI runs on `:8000`.

Decision of record: **Option A.** Update the `vite.config.js` proxy target `4000 → 8000` and keep `/api/*` compatibility routes on the FastAPI side; `VITE_API_BASE_URL` stays optional/unused for local dev and no CORS config is required.

- Option A (chosen, smallest change): proxy `/api/*` to FastAPI on `:8000` via Vite.
- Option B (not used): make `leadApi.js` prefix requests with `VITE_API_BASE_URL` and call FastAPI directly. This requires CORS on the backend plus the `X-API-Key` header from `VITE_FORM_API_KEY`. Keep this path in mind only if the form is ever deployed on a different origin than the API.

## Removal Checklist

Delete or rewrite (otherwise `vitest.config.js` and `package.json` break):

- `server/**` — entire Express backend (`app.js`, `index.js`, `index.test.js`, `config/env.js`, `modules/leads/*` including `amocrm.client.js`).
- `scripts/test-flow.js` — amoCRM proxy smoke test (referenced by `npm run test:flow`).
- `test/integration/mock-api.test.js` — fake Express mock test (`task.md` BUG-01); delete it.
- `test/setup/vitest.setup.js` — **trim, do not delete.** This file currently both boots the fake Express mock *and* runs `import '@testing-library/jest-dom/vitest'`. `vitest.config.js` references it via `setupFiles`. Remove only the Express-mock half and keep the `@testing-library/jest-dom/vitest` import, otherwise the React tests lose `toBeInTheDocument()` / `toHaveValue()` matchers. Leave the `vitest.config.js` `setupFiles` entry pointing at the trimmed file. (If you prefer to delete the file, move the jest-dom import into a new setup file and update `vitest.config.js` to point at it.)
- `package.json` — drop scripts `server`, `dev:all`, `test:flow`; drop deps no longer used by the frontend-only Node side: `express`, `node-fetch`, `concurrently`, and `dotenv` (the audit confirmed `dotenv` is only imported by `server/config/env.js`, so it is unused once `server/**` is removed).
- `CLAUDE.md` — still documents amoCRM env vars and the Express structure; rewrite for the FastAPI MVP.
- `.env.example` — replace amoCRM vars (`AMO_BASE_URL`, `AMO_TOKEN`, `AMO_RESPONSIBLE_ID`, `API_PORT`) with the FastAPI/Sheets/Telegram/LiteLLM vars below.

## Dependencies

Python dependencies (pin versions at implementation time; ranges shown for intent):

```text
fastapi
uvicorn[standard]
pydantic>=2
pydantic-settings
python-dotenv
httpx
litellm
google-api-python-client
google-auth
structlog

# test/dev
pytest
anyio            # or pytest-asyncio, to test async services directly
ruff
```

Testing note: external clients (`LiteLLMClient`, `GoogleSheetsClient`, `TelegramNotifier`) are tested via dependency injection of fakes, not by HTTP interception. `pytest-httpx` only intercepts `httpx` calls, so it does not cover the `litellm` or `google-api-python-client` SDK calls — it was dropped from the list. Use `TestClient` (Starlette) for API tests and inject fake clients into `LeadProcessingService`. The `TelegramNotifier` uses raw `httpx` (no SDK), so its calls *could* be `pytest-httpx`-intercepted, but injecting a fake notifier keeps all three clients tested the same way.

Note on async: `litellm.completion` and the Google Sheets client are **synchronous** (see SDK Integration Shapes). If `LeadProcessingService` is `async`, wrap those calls with `fastapi.concurrency.run_in_threadpool` / `anyio.to_thread.run_sync`, or use `litellm.acompletion`. Keep `anyio` in the dev deps to test async service methods directly.

Recommended environment:

```text
FASTAPI_PORT=8000
FORM_API_KEY=change-me
DEMO_MODE=true

LITELLM_MODEL=openai/gpt-4o-mini
OPENAI_API_KEY=

GOOGLE_SHEETS_SPREADSHEET_ID=
GOOGLE_SHEETS_RANGE=Leads!A:S
GOOGLE_SERVICE_ACCOUNT_EMAIL=
# Store the PEM with literal \n escapes on one line and un-escape at load time,
# or point to a key file path instead.
GOOGLE_PRIVATE_KEY=

TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=

# Frontend (.env at repo root, VITE_ prefix is required for client exposure)
VITE_API_BASE_URL=http://localhost:8000
VITE_FORM_API_KEY=change-me
```

Notes:

- `GOOGLE_SHEETS_RANGE=Leads!A:S` is columns A–S = 19 fields, matching the table in `lead_processing_mvp_summary_tz.md` §10. Keep the column count in sync with the row the Sheets client writes.
- `GOOGLE_PRIVATE_KEY` from a service account contains newlines; loading it from `.env` requires replacing literal `\n` with real newlines (common Google-auth pitfall) — handle this in `config.py`.
- If Option A (Vite proxy) is used for wiring, `VITE_API_BASE_URL` is optional; if Option B (direct calls) is used, the backend needs CORS configured for the Vite origin.

## SDK Integration Shapes (verified)

These shapes were confirmed against current upstream docs (Context7: `/berriai/litellm`, `/googleapis/google-api-python-client`, `/websites/core_telegram_bots_api`) and re-verified during the 2026-06-05 audit. They are the reference contract for the three client adapters; this section supersedes the missing `logs/PREFLIGHT.sdk-fastapi-integrations.md` for the SDK-shape question.

Re-verification notes (2026-06-05):

- LiteLLM `completion(model, messages, response_format=..., api_key=..., timeout=...)` confirmed; output is OpenAI-shaped at `response.choices[0].message.content`; `acompletion` is the native async entry point. `response_format` accepts a dict (`{"type": "json_object"}`) or a Pydantic model.
- Google Sheets `service.spreadsheets().values().append(spreadsheetId, range, valueInputOption, insertDataOption, body={"values": [[...]]}).execute()` confirmed; the success payload nests results under `updates` (`updates.updatedRows`, `updates.updatedCells`, `updates.updatedRange`). `from_service_account_info(info, scopes=SCOPES)` is the inline-credentials path; `from_service_account_file(path, scopes=SCOPES)` is the optional key-file path.
- Telegram `sendMessage` requires `chat_id` (int or `@username`) and `text` (1–4096 chars after parsing); responses are `{"ok": true, "result": {...}}` or `{"ok": false, "error_code": ..., "description": ...}`. With `parse_mode: "HTML"` only `<`, `>`, `&` need escaping (named entities `&lt; &gt; &amp;` are supported).

### LiteLLM (`LiteLLMClient`)

- Call `litellm.completion(model=..., messages=[...], response_format={"type": "json_object"}, api_key=..., timeout=...)`. `model` follows the `provider/model` form already in the env sample (`openai/gpt-4o-mini`); the key can come from `OPENAI_API_KEY` env or the explicit `api_key` param.
- Output is OpenAI-shaped and consistent across providers: read the text from `response.choices[0].message.content`. Do **not** use `response.content[0].text` (that is a different, Anthropic-style accessor and will break for OpenAI models).
- The `content` is a string; parse it with `json.loads` and then validate with Pydantic. JSON mode reduces but does not guarantee valid JSON — keep the fallback for both "AI unavailable" and "invalid JSON" paths.
- Exceptions are mapped to OpenAI-style types importable from `litellm` (e.g. `RateLimitError`, `Timeout`, `APIConnectionError`, `APIError`, `AuthenticationError`, `BadRequestError`, `ContentPolicyViolationError`, `InternalServerError`). Catch these in the client and trigger the deterministic fallback rather than letting them bubble to the request handler.
- `async` note: `litellm.completion` is synchronous. Either expose the client method as sync and call it from the service via `anyio.to_thread.run_sync` / `fastapi.concurrency.run_in_threadpool`, or use `litellm.acompletion` for a native async call. Pick one and keep the service signature consistent.

### Google Sheets (`GoogleSheetsClient`)

- Auth with a service account. Because the key is provided inline via env (`GOOGLE_SERVICE_ACCOUNT_EMAIL` + `GOOGLE_PRIVATE_KEY`), build credentials with `service_account.Credentials.from_service_account_info({...}, scopes=SCOPES)` rather than `from_service_account_file` (the file variant requires a JSON path on disk). Support a key-file path as an optional alternative.
- `SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]`.
- Build the service with `build("sheets", "v4", credentials=credentials)` and append with the call below:

```python
service.spreadsheets().values().append(
    spreadsheetId=GOOGLE_SHEETS_SPREADSHEET_ID,
    range=GOOGLE_SHEETS_RANGE,          # e.g. "Leads!A:S"
    valueInputOption="RAW",             # or "USER_ENTERED" to let Sheets parse numbers/dates
    insertDataOption="INSERT_ROWS",
    body={"values": [[...19 cells...]]},
).execute()
```

- One lead = one inner array of 19 cells, ordered to match `lead_processing_mvp_summary_tz.md` §10 (A–S). The success response carries `updates.updatedRows` / `updates.updatedRange` — log those for the "append visible in result/logs" test.
- `.execute()` raises `googleapiclient.errors.HttpError` on API failure; catch it so a Sheets outage is recorded in the result/logs and (in demo mode) does not crash the demo.
- The client library is synchronous (same threadpool/async consideration as LiteLLM applies).

### Telegram (`TelegramNotifier`)

- No SDK dependency needed — call the HTTP API directly with `httpx`: `POST https://api.telegram.org/bot<TELEGRAM_BOT_TOKEN>/sendMessage` with JSON body `{"chat_id": TELEGRAM_CHAT_ID, "text": ..., "parse_mode": "HTML"}`.
- `chat_id` may be an integer or an `@username` string; `text` is 1–4096 chars after entity parsing. Prefer `parse_mode: "HTML"` over `MarkdownV2` — the TZ §11 message uses emoji and free text, and HTML needs only `<`, `>`, `&` escaped, while MarkdownV2 requires escaping a long list of characters.
- On success the API returns `{"ok": true, "result": {...Message...}}`; on failure `{"ok": false, "error_code": ..., "description": ...}`. Treat a non-2xx status or `ok: false` as a notification failure — log it, but per the assumptions it must **not** block the lead response.

## Test Plan

Backend tests:

- `test_normalizer.py`
  - phone `+38 (067) 123-45-67` becomes `+380671234567`;
  - email becomes lowercase;
  - budget `3000 USD` becomes value `3000` and currency `USD`;
  - empty source becomes `unknown`.
- `test_classifier.py`
  - concrete need + contact + budget returns `hot`;
  - clear need without budget returns `warm`;
  - vague/short request returns `cold`.
- `test_lead_processing.py`
  - happy path calls fake LiteLLM, fake Sheets, and fake Telegram;
  - response includes `lead_id`, `request_id`, `summary`, `lead_type`, and `recommended_next_step`.
- `test_lead_processing_failures.py`
  - AI unavailable uses fallback;
  - invalid LLM JSON uses fallback;
  - Sheets append failure is visible in result/logs;
  - Telegram failure does not block lead processing.
- `test_leads_api.py`
  - valid lead returns processed response;
  - invalid payload returns `422`;
  - missing contact returns validation error;
  - missing API key returns `401`;
  - draft without contact returns `204`;
  - draft with contact is processed as `draft`.

Frontend tests:

- submit payload includes the full phone (UI dial-code prefix + typed digits), asserted against the brand prefix `+359` (per the BUG-05 fix);
- draft persistence includes request purpose (`requestPurpose` survives reload);
- success message does not mention amoCRM (the current copy lives in `useLeadForm.handleSubmit`; `src/features/lead-form/__tests__/LeadForm.test.jsx` has no existing amoCRM assertion, so add a new one that checks the updated success text);
- response is read with snake_case fields (`lead_id` / `session_id`, see Response Contract) — session mapping and draft clear still work;
- debug output is not rendered in production (`import.meta.env.DEV` gate);
- API client targets FastAPI (proxy target `:8000` or `VITE_API_BASE_URL`), and sends `X-API-Key` on `/leads` where required.

Verification commands:

```bash
python -m pytest backend/tests
python -m ruff check backend
npm test -- --run
npm run lint
npm run build
npm audit
# confirm no tracked amoCRM references remain in product code/config (expect no output)
# NOTE: do not scan all of docs/ — this plan file and the swarm-prompts/logs intentionally
# mention amoCRM. Scope the check to product sources and the docs you actually rewrote.
rg -n "amocrm|amoCRM|AMO_" README.md docs/integration.md .env.example CLAUDE.md package.json src || true
```

## Documentation And Cleanup

- Rewrite `README.md` for the actual MVP:
  - product flow;
  - FastAPI run command;
  - React run command;
  - curl example;
  - Google Sheets setup;
  - Telegram setup;
  - LiteLLM model configuration;
  - demo mode behavior.
- Add `examples/lead.payload.json`.
- Replace `docs/integration.md` with architecture notes for:
  - monolith core;
  - clients/adapters;
  - failure behavior;
  - structured logs.
- Remove tracked references to:
  - `amoCRM`
  - `amocrm`
  - `AMO_BASE_URL`
  - `AMO_TOKEN`
  - `AMO_RESPONSIBLE_ID`
  - and update `CLAUDE.md` (still lists amoCRM env + Express structure) and `package.json` scripts/deps (see Removal Checklist).

## Decisions Of Record

These were open in earlier drafts and are now resolved to the recommended defaults. Treat them as settled for the MVP:

- **Response field casing → snake_case API.** The wire format is snake_case (`lead_id`, `request_id`, …), matching the TZ and Python conventions. Update the three frontend read sites (`useLeadForm.handleSubmit`, `useLeadForm.sendDraft`, `useLeadSession.applySessionUpdate`) to snake_case and cover with a frontend test. See Response Contract.
- **`/leads/draft` auth → unauthenticated (option 1).** Protect `/leads` with `X-API-Key`; leave `/leads/draft` open so the `navigator.sendBeacon` path keeps working (beacons cannot send custom headers). Optionally rate-limit the draft endpoint. See Key Changes.
- **Frontend wiring → Option A (Vite proxy).** Point the `vite.config.js` proxy at FastAPI (`4000 → 8000`) and keep `/api/*` compatibility routes on the backend. `VITE_API_BASE_URL` stays optional; no CORS needed for local dev.
- **Phone country prefix → `+359` (Bulgaria), UI-driven.** The "Болгарский дом" brand wants `+359` (`task.md` BUG-04/05/06). The TZ `+380671234567` is illustrative sample data, not a requirement. Fix the `PhoneInput.jsx` label to `+359` and concatenate that same prefix with the typed digits in the payload builder — do not hardcode a prefix in `buildPayload`; read it from the shared source the UI label uses. Server-side normalization must accept an already-prefixed E.164 number and not assume a country. Add the frontend test against `+359`.
- **Preflight gate → satisfied by this plan.** `logs/SWARM_PLAN.fastapi-mvp.md` lists `sdk-fastapi-integrations` as an **advisory** gate (`kind: advisory`, `blocked_workers: backend-pipeline, frontend-client, docs-config`) whose report `logs/PREFLIGHT.sdk-fastapi-integrations.md` is missing. The SDK-shape question it covered is answered by the **SDK Integration Shapes (verified)** section above (Context7-confirmed). Generating the formal `PREFLIGHT.*.md` file is optional and only needed if the swarm tooling requires the artifact to exist; if so, copy the SDK Integration Shapes section into it with the control fields `gate_result: pass`, `plan_revision_required: false`, `blocked_workers: []`, `next_skill: swarm-launch`.

## Assumptions

- This is an MVP, not production infrastructure.
- No DB, no queue, no Celery, no Redis.
- Google Sheets is the persistence layer.
- Telegram notifications are sent for both submitted and draft/abandoned leads.
- Telegram failure should be logged but should not block the API response.
- Google Sheets failure should be visible in the result/logs; in demo mode it should not crash the demo.
- LiteLLM is preferred over a direct OpenAI SDK dependency.
- LLM output is never trusted directly; it must be parsed and validated with Pydantic.
- Structured logs use `structlog`.
