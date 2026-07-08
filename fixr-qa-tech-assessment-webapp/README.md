# Ticketing Web App (E2E Test Target)

A deliberately simple Next.js UI over the ticketing seat-hold → checkout API,
built as a fixed target for QA candidates to write **browser** tests against
(Selenium/Playwright/etc). It pairs with the Django API in `fixr-qa-tech-assessment-app`.

## Architecture
Client-component screens talk only to **same-origin** Next.js proxy routes
(`/app/api/*`), which server-side forward to the Django API and return its
status + JSON verbatim. The API base URL is a server-only env var — the browser
never calls the API directly, so no CORS changes are needed on the API.

## Prerequisites
- The Django API running (default `http://127.0.0.1:8000`), migrated + seeded.
- Docker

## Spin up environment
There is a docker-compose.yml in the base of the project that will spin up the server, frontend, and postgres DB that you will need for the assignment.
The below set up instructions are for running the frontend specifically and should not be needed.

## Run
```bash
# 1) Start the API (in the API repo):
cd ../fixr-qa-tech-assessment-app && source .venv/bin/activate
python manage.py migrate && python manage.py seed_demo_data && python manage.py runserver

# 2) Start the web app (here):
nvm use            # Node 20
npm install
cp .env.example .env   # adjust API_BASE_URL if your API isn't on :8000
npm run dev            # http://localhost:3000
```

## Env vars
| Var | Default | Purpose |
|-----|---------|---------|
| `API_BASE_URL` | `http://127.0.0.1:8000` | Server-only; where the Django API runs. |
| `NEXT_PUBLIC_DEFAULT_EVENT_ID` | `1` | Pre-fills the event id on the home page. |

> Note: the API's `reset` deletes and recreates rows, so the event id climbs
> across resets. The UI always navigates by the id `reset` returns; tests should
> read the current event id from the URL rather than hardcoding `1`.

## Screens
- `/` — enter an event id → **View seats**; load any order by id; **Reset demo data**.
- `/events/{eventId}/seats` — 10×10 grid; available seats selectable (1–6); **Place hold** → order page.
- `/orders/{orderId}` — status, live hold countdown, payment-token presets, **Checkout** / **Release** / **Force expire**.

## Idempotency
The app generates one Idempotency-Key per order (stored in `localStorage`, shown
on the order page) and reuses it across checkout clicks — so clicking Checkout
twice is idempotent (the second call replays the first result; seats sell once).

## Payment tokens (from the API's mock provider)
`tok_success` → paid · `tok_decline` → 402 · `tok_timeout` → 504 (stays held) ·
`tok_delay_<n>` → succeeds after n seconds · anything else → declined.

## Endpoints (same-origin proxy)
The browser calls these Next.js routes (no trailing slash); each forwards to the
matching Django endpoint and returns its status + body unchanged:

| UI route | → Django |
|----------|----------|
| `GET /api/events/{id}/seats` | `GET /api/events/{id}/seats/` |
| `POST /api/orders` | `POST /api/orders/` |
| `GET /api/orders/{id}` | `GET /api/orders/{id}/` |
| `POST /api/orders/{id}/release` | `POST /api/orders/{id}/release/` |
| `POST /api/orders/{id}/checkout` | `POST /api/orders/{id}/checkout/` (forwards `Idempotency-Key`) |
| `POST /api/test/reset` | `POST /api/test/reset/` |
| `POST /api/test/expire-holds` | `POST /api/test/expire-holds/` |

## data-testid contract (for test authors)
| testid | Where | Notes |
|--------|-------|-------|
| `home-heading`, `event-id-input`, `view-seats-btn` | home | |
| `order-id-input`, `view-order-btn`, `reset-demo-btn` | home | |
| `seats-heading`, `seat-grid`, `selection-count` | seats | |
| `seat-<LABEL>` | seats | e.g. `seat-A1`; carries `data-status` = available/held/sold; `disabled` when not available |
| `place-hold-btn`, `refresh-seats-btn` | seats | place-hold disabled unless 1–6 selected |
| `order-heading`, `order-status`, `countdown` | order | `countdown` carries `data-expired` |
| `idempotency-key`, `order-seats`, `order-seat-<LABEL>` | order | order-seat carries `data-status` |
| `token-picker`, `token-tok_success`, `token-tok_decline`, `token-tok_timeout`, `token-input` | order | |
| `checkout-btn`, `release-btn`, `expire-btn`, `refresh-order-btn` | order | |
| `error-banner`, `error-code`, `error-detail` | all | renders the API's `{error_code, detail}` |

## Example Selenium tests
See `selenium_tests/` — happy path, held-seat-disabled, idempotent double-click,
payment declined, and force-expire→hold_expired. These are a starter reference;
candidates write the full suite. They use Selenium Manager (no manual chromedriver).
```bash
cd selenium_tests && pip install -r requirements.txt
# With API + web app running:
pytest -v
```
