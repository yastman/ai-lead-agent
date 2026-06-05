# Lead Form MVP

React + Express MVP that sends completed and abandoned lead form submissions to amoCRM.

## Stack

- React + Vite for the UI
- Tailwind CSS for styling
- Express proxy that talks to amoCRM via their REST API

## Project Structure

```text
src/
  app/                         # frontend composition root
  features/lead-form/          # lead form feature module
    api/                       # browser API client
    components/                # presentational React components
    hooks/                     # form, draft, and session state
    constants.js               # feature constants and labels
server/
  config/                      # runtime configuration
  modules/leads/               # backend lead domain module
    amocrm.client.js           # amoCRM integration
    lead.routes.js             # Express routes
    lead.service.js            # lead workflow orchestration
    session-store.js           # in-memory session mapping
  app.js                       # Express app factory
  index.js                     # process entrypoint
test/
  setup/                       # Vitest setup and mock API
  integration/                 # integration tests
```

## Prerequisites

1. Duplicate `.env.example` → `.env`.
2. Set the following variables:
   - `AMO_BASE_URL` – e.g. `https://example.amocrm.ru`
   - `AMO_TOKEN` – long-lived token issued in amoCRM
   - `AMO_RESPONSIBLE_ID` – ID of the manager who will receive the lead
   - `API_PORT` – optional, defaults to `4000`
3. Install dependencies:
   ```bash
   npm install
   ```

## Development workflow

- Run UI + proxy together:
  ```bash
  npm run dev:all
  ```
  Vite runs on `http://localhost:5173`, and all `/api/*` calls are proxied to the local Express server.
- Run only the proxy: `npm run server`
- Run only Vite: `npm run dev`
- Run checks:
  ```bash
  npm run lint
  npm test -- --run
  npm run build
  ```

## Production build

```bash
npm run build
```

Static files land in `dist/`. Start the proxy with `npm run server` and make sure the same `.env` is available in production.

## What the form does

- Validates that at least phone or email is present.
- Sends completed submissions to `/api/leads`; the proxy creates a full deal in amoCRM and adds a note with all fields.
- Autosaves form data to `localStorage`, so the visitor sees their progress when returning.
- Uses a persistent `sessionId`/`leadId` mapping so every autosave updates the same amoCRM deal instead of creating duplicates.
- Every ~6 seconds after the user enters contact data, `/api/leads/draft` is called to create a “Draft” lead with a note explaining that the user did not press “Send”.
- On `beforeunload`, the form sends the same draft payload with `navigator.sendBeacon`, capturing users who close the tab.
- Status messages at the bottom of the form show success/error, draft state, and debug details during the demo.
- CLI integration test:
  ```bash
  npm run test:flow
  ```
  The script starts the proxy, sends a draft and a final submission, and prints amoCRM responses — handy for smoke-testing without manual input.

See `docs/integration.md` for a deeper dive into the amoCRM setup and API payloads.
