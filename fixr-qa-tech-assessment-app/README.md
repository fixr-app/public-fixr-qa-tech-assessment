# Ticketing — Seat Hold → Checkout API

A small Django/DRF API for a ticketing seat-hold and checkout flow. Built as a target for QA candidates to write automated tests against.

## Stack
Python 3.12 · Django 5.x · Django REST Framework · drf-spectacular · SQLite (default) / Postgres.

## Architecture
Strict **View → Service → Model**:
- **Views** (`ticketing/views.py`) — I/O only: parse, validate, call a service, serialize, map status codes.
- **Services** (`ticketing/services/`) — ALL business logic; raise domain exceptions, never touch HTTP.
- **Models** (`ticketing/models.py`) — fields, relations, DB constraints only.
- **Error mapping** (`ticketing/error_handling.py`) — the only place domain exceptions become `{error_code, detail}` responses.

## Prerequisites
- Docker

## Spin up environment
There is a docker-compose.yml in the base of the project that will spin up the server, frontend, and postgres DB that you will need for the assignment.
The below set up instructions are for running the API specifically and should not be needed.

## Quick start (SQLite, zero setup)
```bash
pyenv install -s 3.12.7 && pyenv local 3.12.7
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo_data
python manage.py runserver
```
API docs (Swagger UI): http://127.0.0.1:8000/api/docs/ · OpenAPI schema: http://127.0.0.1:8000/api/schema/

## Postgres
SQLite (the zero-setup default) serializes writes database-wide; Postgres runs
writes in parallel. To run against Postgres:
```bash
docker compose up -d
export DATABASE_URL=postgres://ticketing:ticketing@localhost:5432/ticketing
python manage.py migrate && python manage.py seed_demo_data
python manage.py runserver
```

## Configuration (env vars)
Copy `.env.example` to `.env` to override locally (loaded automatically via python-dotenv).

| Var | Default | Purpose |
|-----|---------|---------|
| `DATABASE_URL` | `sqlite:///db.sqlite3` | DB connection. |
| `HOLD_DURATION_SECONDS` | `600` | Seat hold lifetime. Set low (e.g. `2`) to test expiry fast. |
| `TEST_ENDPOINTS_ENABLED` | `true` | Enables `/api/test/*` (404 when off). |
| `SECRET_KEY`, `DEBUG` | dev defaults | Standard Django. |

## Business rules
- An order holds **1–6 seats** (0 or >6 → `400 invalid_seat_count`).
- Holds last `HOLD_DURATION_SECONDS`; held seats are unavailable to others.
- A seat is never sold to two orders nor held by two at once.
- A held order can be released (seats → available).
- An expired hold frees its seats and the order becomes `expired`.
- Checkout sells held seats on payment success; on decline/timeout the order stays held (if the window is still open). A checkout after expiry fails with `hold_expired` and does not sell.
- Checkout is **idempotent** (global, Stripe-style): the same `Idempotency-Key` + same order + same token replays the original result and never charges or sells twice; reusing a key with a different order or token → `409 idempotency_key_conflict`. The key is recorded on successful checkout only — a declined/timed-out attempt leaves the order held and the key free to retry.

## Payment test tokens
The mock provider resolves the outcome purely from `payment_token` (no global state, parallel-safe):

| Token | Outcome |
|-------|---------|
| `tok_success` | success (200, order paid, seats sold) |
| `tok_decline` | declined (`402 payment_declined`, order stays held) |
| `tok_timeout` | provider timeout (`504 payment_timeout`, order stays held) |
| `tok_delay_<n>` | sleep `n` seconds then succeed |
| anything else | declined |

## Endpoints
All errors return `{ "error_code": "...", "detail": "..." }`.

### `GET /api/events/{event_id}/seats/`
```bash
curl -s http://127.0.0.1:8000/api/events/1/seats/
# [{"id":1,"label":"A1","status":"sold"}, ...]
```
Errors: `404 event_not_found`.

### `POST /api/orders/` — place a hold
```bash
curl -s -X POST http://127.0.0.1:8000/api/orders/ \
  -H 'Content-Type: application/json' \
  -d '{"event_id": 1, "seat_ids": [5, 6]}'
# 201 {"id":2,"event":1,"status":"held","hold_expires_at":"...","created_at":"...","seats":[...]}
```
Errors: `400 invalid_seat_count`, `404 event_not_found`/`seat_not_found`, `409 seat_unavailable`.

### `GET /api/orders/{order_id}/`
```bash
curl -s http://127.0.0.1:8000/api/orders/2/
```
Errors: `404 order_not_found`.

### `POST /api/orders/{order_id}/release/`
```bash
curl -s -X POST http://127.0.0.1:8000/api/orders/2/release/
```
Errors: `404 order_not_found`, `409 order_not_releasable`.

### `POST /api/orders/{order_id}/checkout/`
Requires the `Idempotency-Key` header.
```bash
curl -s -X POST http://127.0.0.1:8000/api/orders/2/checkout/ \
  -H 'Content-Type: application/json' \
  -H 'Idempotency-Key: order-2-attempt-1' \
  -d '{"payment_token": "tok_success"}'
# 200 {"id":2,"status":"paid",...}
```
Errors: `400 missing_idempotency_key`, `409 hold_expired`, `409 order_not_payable`, `402 payment_declined`, `504 payment_timeout`, `409 idempotency_key_conflict`.

## Test / time-control endpoints
Gated by `TEST_ENDPOINTS_ENABLED` (on by default; return 404 when off).

### `POST /api/test/expire-holds/`
Force expiry. Optional `{"order_id": N}` expires one order immediately; otherwise sweeps all holds past their deadline.
```bash
curl -s -X POST http://127.0.0.1:8000/api/test/expire-holds/ \
  -H 'Content-Type: application/json' -d '{"order_id": 2}'
# with order_id: the updated order; without: {"expired_count": N}
```

### `POST /api/test/reset/`
Wipe and re-seed to the demo state (one event "Demo Arena", 10×10 seat map A1..J10, a few seats pre-sold, one order pre-held).
```bash
curl -s -X POST http://127.0.0.1:8000/api/test/reset/
# {"event_id":1,"held_order_id":2}
```

## Running our smoke tests
```bash
pytest -v
```
These are minimal verification tests — the candidate writes the real suite.
`tests/conftest.py` shrinks `HOLD_DURATION_SECONDS` to 2s for the test session.
