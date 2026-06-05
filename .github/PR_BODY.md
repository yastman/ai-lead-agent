## Summary

Replaces the Express/amoCRM backend with a FastAPI Python monolith per the implementation plan in `docs/fastapi-mvp-implementation-plan.md`.

```
React form → FastAPI → validate + normalize → LiteLLM AI → Google Sheets + Telegram → response
```

---

## Backend (new)

- `GET /health` — unauthenticated liveness check
- `POST /leads` — full pipeline, protected by `X-API-Key`
- `POST /leads/draft` — draft/abandoned lead, **no auth** (beacon-compatible)
- `/api/*` compat routes so the Vite proxy keeps working without any client changes
- **LeadProcessingService** pipeline: Pydantic validation → normalization → LiteLLM AI summary/classification → deterministic fallback if AI unavailable → Google Sheets append (19-col `Leads!A:S`) → Telegram HTML notification → structured response
- **Clients**: `LiteLLMClient`, `GoogleSheetsClient`, `TelegramNotifier` — all injectable fakes in tests
- **51 backend tests** (pytest + anyio): normalizer, classifier, service happy-path, failure paths (AI down, Sheets error, Telegram error), API layer

## Frontend changes

- `leadApi.js` — sends `X-API-Key` header on `submitLead` via `VITE_FORM_API_KEY`; draft endpoint stays header-free
- `useLeadForm` / `useLeadSession` — read snake_case `lead_id` / `session_id` from API response (Response Contract)
- `FormStatus.jsx` — debug `<pre>` gated behind `import.meta.env.DEV` (BUG-11 fix)
- `useLeadForm` — `requestPurpose` persisted to localStorage draft (BUG-08 fix)
- `vite.config.js` — proxy target `4000 → 8000`
- **28 frontend tests** all green (3 test files: LeadForm, leadApi, utils)

## Removed

- `server/**` — entire Express backend + amoCRM client
- `scripts/test-flow.js`
- npm deps: `express`, `node-fetch`, `concurrently`, `dotenv`
- npm scripts: `server`, `dev:all`, `test:flow`

## Updated docs / config

- `README.md` — FastAPI quickstart, curl example, Sheets/Telegram/LiteLLM setup
- `CLAUDE.md` — new project structure and commands
- `.env.example` — FastAPI/Sheets/Telegram/LiteLLM vars (no amoCRM)
- `docs/integration.md` — architecture, failure behavior, 19-column schema

## Test results

```
backend: 51 passed in 0.21s
frontend: 28 passed
ruff: All checks passed
vite build: ✓ built successfully
amoCRM refs in product code: 0 (only in test assertions verifying absence)
```

## How to run

```bash
# Backend
backend/.venv/bin/python -m uvicorn backend.app.main:app --reload --port 8000

# Frontend (new terminal)
npm run dev
```
