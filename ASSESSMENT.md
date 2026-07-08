# Senior QA Engineer — Technical Assessment: Seat Hold & Checkout

## Context

This assessment uses a purpose-built ticketing system as its subject. The feature under test is the critical path in any high-demand on-sale: the moment between a customer selecting seats and completing payment. It is the most failure-prone moment in the flow — seats must be protected from other buyers while the current buyer pays, payment can succeed, fail, or disappear mid-flight, and the whole thing must remain correct under concurrent load. Your job is to design and partially implement a test strategy for this flow.

---

## 1. The Feature Under Test (the contract)

The following is the original PM specification for the seat hold and checkout feature. It is the contract. The running apps are the system under test — they are not the source of truth.

### Seat statuses

Each seat is in one of three states at all times:

- **available** — can be selected and held by a new customer
- **held** — reserved for a specific order; no other order can claim it
- **sold** — permanently assigned to a paid order; cannot be re-claimed or re-sold

### Hold rules

- A customer selects between 1 and 6 seats to hold in a single order. Orders with 0 seats or more than 6 seats are invalid.
- On a successful hold, the selected seats move from `available` to `held` and are unavailable to all other customers for the duration of the hold window.
- The hold lasts **10 minutes** from creation. After 10 minutes, the hold expires automatically: the seats return to `available` and the order is marked `expired`.
- A customer may manually release their hold at any time before expiry. Released seats immediately return to `available`.
- A seat must never be sold to two different customers.

### Payment

- Checkout triggers an **asynchronous call to a third-party payment provider**. The provider call can take anywhere from a fraction of a second to occasionally tens of seconds.
- The provider returns one of three outcomes:
  - **Success** — the order is marked `paid`; all held seats move to `sold`; a confirmation is sent to the customer.
  - **Failure (decline)** — the payment is rejected; the order remains `held`; the customer may retry within the original 10-minute hold window.
  - **Timeout** — the provider does not respond in time; the order remains `held`; the customer may retry within the original 10-minute hold window.
- If the hold has already expired at checkout time, the checkout fails; seats are not sold.

---

> **Note:** This spec is written as a PM would hand it over — deliberately incomplete in places. Noticing that is part of the exercise. It is the contract; the running apps are the system under test, not the source of truth.

---

## 2. The System Under Test

The assessment repo contains two purpose-built, fixed target applications. You may adjust configuration and environment variables, but do not modify the application source code.

### 2a. API — Django/DRF (`fixr-qa-tech-assessment-app`)

A Python/Django REST API implementing the seat hold and checkout domain.

**Starting up the Assignment**
This is the preferred way to run the assignment as it requires minimal set up. The manual commands to spin up the assessment are also provided below, and in the relevant READMEs.
There is a docker-compose.yml available in the root of the project, it will spin up the Postgres DB, API, and app. The API can be accessed on http://127.0.0.1:8000, and the app on http://127.0.0.1:3000. This will also seed data into the DB for you to start the assessment, but feel free to create more data if necessary.

To spin up the assignment run
```bash
docker-compose up
```

**Manual: Quick start (SQLite — zero extra setup):**

```bash
cd fixr-qa-tech-assessment-app
pyenv install -s 3.12.7 && pyenv local 3.12.7
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo_data
python manage.py runserver
```

API docs (Swagger UI): http://127.0.0.1:8000/api/docs/
OpenAPI schema: http://127.0.0.1:8000/api/schema/

**Manual: Postgres Set up:**

```bash
docker compose up -d
export DATABASE_URL=postgres://ticketing:ticketing@localhost:5432/ticketing
python manage.py migrate && python manage.py seed_demo_data
python manage.py runserver
```

**Key environment variables:**

| Var | Default | Purpose |
|-----|---------|---------|
| `DATABASE_URL` | `sqlite:///db.sqlite3` | DB connection |
| `HOLD_DURATION_SECONDS` | `600` | Seat hold lifetime. Set low (e.g. `2`) to test expiry fast |
| `TEST_ENDPOINTS_ENABLED` | `true` | Enables `/api/test/*` endpoints (404 when off) |

### 2b. Web App — Next.js (`fixr-qa-tech-assessment-webapp`)

A Next.js browser UI over the API, built as a fixed target for Selenium/Playwright tests.

**Architecture note:** The browser calls same-origin Next.js proxy routes (`/app/api/*`) — `/app/api/` is the Next.js source-directory convention, not the URL path the browser uses. The actual URLs the browser calls are `/api/…` (e.g. `/api/orders`, `/api/events/{id}/seats`). These routes server-side forward to the Django API. The API base URL is a server-only env var — no CORS changes needed.

**Manual: Quick start:**

```bash
cd fixr-qa-tech-assessment-webapp
nvm use            # Node 20 (.nvmrc is set)
npm install
cp .env.example .env   # adjust API_BASE_URL if your API is not on :8000
npm run dev            # http://localhost:3000
```

**Screens:**

- `/` — enter an event id; load any order; reset demo data
- `/events/{eventId}/seats` — 10×10 seat grid; select 1–6 seats; place hold
- `/orders/{orderId}` — order status, live hold countdown, payment-token presets, checkout/release/force-expire

### 2c. Harness hooks — mapping spec risks to test controls

| Spec risk area | Harness hook | Notes |
|---|---|---|
| Timing / hold expiry | `HOLD_DURATION_SECONDS` env var | Set to `2` to make holds expire in seconds without sleeping |
| Timing / hold expiry | `POST /api/test/expire-holds/` | Force-expires a specific order (`{"order_id": N}`) or sweeps all past-deadline holds |
| Async payment outcomes | `tok_success` | Payment succeeds; order → paid, seats → sold |
| Async payment outcomes | `tok_decline` | Payment declined (402); order stays held |
| Async payment outcomes | `tok_timeout` | Provider timeout (504); order stays held |
| Async payment outcomes | `tok_delay_<n>` | Sleeps `n` seconds then succeeds |
| Concurrent requests / load | Postgres (`DATABASE_URL`) | SQLite serializes writes DB-wide; only Postgres runs writes in parallel |
| State reset between tests | `POST /api/test/reset/` | Wipes and re-seeds: one event "Demo Arena", 10×10 seat map A1..J10, a few pre-sold seats, one pre-held order. Response body: `{"event_id": N, "held_order_id": M}` — read `event_id` here rather than hardcoding `1` |
| UI element targeting | `data-testid` contract | Full table in `fixr-qa-tech-assessment-webapp/README.md`; note `seat-<LABEL>` carries `data-status` (available/held/sold) |

**Important:** The `reset` endpoint deletes and recreates rows, so the event id climbs across resets. The UI navigates by the id that `reset` returns. Tests should read the current event id from the URL rather than hardcoding `1`.

**Where the READMEs are the reference:** the READMEs document current observed behavior. Where the running app or its documentation exceeds or diverges from the PM spec above, that is a finding worth documenting.

### Running the starter test suites

The repo ships with two starter test suites. These are a reference — they are **not** your deliverable, and you must not modify them.

**API smoke tests:**

```bash
cd fixr-qa-tech-assessment-app
pytest -v
```

`tests/conftest.py` sets `HOLD_DURATION_SECONDS` to `2` for the test session.

**Selenium starter tests:**

```bash
# With both API and web app running:
cd fixr-qa-tech-assessment-webapp/selenium_tests
pip install -r requirements.txt
pytest -v
```

These use Selenium Manager — no manual chromedriver download needed.

---

## 3. What to Produce

### 3a. Written test strategy

This is the backbone of your submission. It should cover:

**Scope and priorities**

What is in scope, what you would test only lightly (and why), and what you are deliberately leaving out given a fixed time budget.

**Key scenarios — grouped and prioritized**

Organize your scenarios by risk area. For each group, call out the critical paths, the edge cases, and the failure modes. Example groupings to consider: hold lifecycle, payment outcomes, API contract correctness, UI flows.

**Risk analysis**

Where is this system most likely to break? What is the impact of each failure mode? What worries you most, and why?

**Non-functional considerations**

- **Load / performance:** on-sale events can see thousands of concurrent requests. What would you test and how?
- **Abuse / security:** hold-hoarding (monopolizing all seats without paying), seat enumeration, idempotency-key abuse. How would you test and mitigate these?
- **Accessibility:** the seat selection grid should be usable by keyboard and screen-reader users. What would you check?

**Automation vs. manual — with levels and rationale**

Which scenarios belong at the unit/service level, which at the API integration level, which in an E2E browser test, and which are better tested manually? Explain the trade-offs that drove your choices.

**Gap analysis and open questions**

What is ambiguous in the PM spec? Where is the running implementation silent, surprising, or divergent from the spec? Ideally, surface these through your own tests rather than just reading the code. These are as valuable as the tests themselves.

---

### 3b. Code sample

**Required — API pytest suite**

File: `fixr-qa-tech-assessment-app/tests/test_candidate_checkout.py`

Write a focused pytest suite covering at minimum:
- One timing/expiry case — use the `POST /api/test/expire-holds/` hook, not a real `sleep`, to force expiry
- Payment outcome cases — decline and timeout must keep the order held; success must sell seats
- Idempotent checkout — replay with the same `Idempotency-Key` returns the original result; a key conflict (same key, different order or token) returns `409 idempotency_key_conflict`
- Any other critical paths you might find important to test.

**Required — browser E2E test**

Suggested file: `fixr-qa-tech-assessment-webapp/e2e_tests/test_candidate_e2e.py`

Write at least one browser-level test that drives the UI via the `data-testid` contract documented in `fixr-qa-tech-assessment-webapp/README.md`. Target a scenario that meaningfully exercises the browser layer — not just a restatement of an API test.

Use whatever E2E framework you prefer — the repo ships a Selenium starter suite as a working reference (and the web app is a fixed target for both Selenium and Playwright), but the tool choice is yours. If you use something other than Selenium, add your test wherever it fits your setup and document how to run it in `SUBMISSION.md`.


Quality of selection beats volume. A small number of well-targeted, deterministic, maintainable tests is more valuable than a large number of shallow or flaky ones.

---

## 4. Ground Rules

- **Time box:** aim for approximately 3–4 hours of focused work.
- **Do not modify the application source.** Configuration and environment variables (`.env`, `HOLD_DURATION_SECONDS`, `DATABASE_URL`, etc.) are fair game and should be documented in your submission. Modifying views, models, services, or the Next.js app source is out of scope.
- **Keep the existing tests intact.** The smoke tests (`tests/test_smoke.py`) and Selenium starter tests (`selenium_tests/test_flows.py`) are a reference baseline. They must continue to pass unmodified. They are not your deliverable.
- **Prefer deterministic tests.** Use the expiry hook (`POST /api/test/expire-holds/`) and the reset endpoint (`POST /api/test/reset/`) over raw `time.sleep()` calls where a hook exists. Flaky tests that depend on real-time timing are a code quality concern.
- **Fill in `SUBMISSION.md`** with everything we need to run your work.
- **Use any tooling you would like to produce your submission.** AI is a valid tool for drafting, brainstorming, and editing. We are interested in your thinking and reasoning, not in whether you wrote every line yourself. 

---

## 5. How We'll Evaluate

**Strategy and thinking**

- Prioritization and risk thinking: did you identify where the real danger is in this flow?
- Edge and adversarial instincts: did you think about edge cases and threats?
- Non-functional coverage: is performance, security, and accessibility treated as part of quality rather than an afterthought?
- Clear communication: can we follow your reasoning? Did you surface the questions you would ask before building?

**Code quality**

- Right test at the right level, matching your own automation rationale
- Readability and maintainability: would another engineer understand and extend this suite?
- Determinism: no flaky sleeps where a hook exists

**What we are explicitly not scoring:**

- Number of test cases
- Specific tools or frameworks chosen
- Formatting polish

We are not looking for a complete test suite — we are looking for evidence of how you think about quality. We will discuss your submission together in the next round.

---

## 6. Submission

Add or fill in the following files in the repo:

| File | What it is |
|------|-----------|
| `fixr-qa-tech-assessment-app/tests/test_candidate_checkout.py` | Your API pytest suite |
| `fixr-qa-tech-assessment-webapp/e2e_tests/test_candidate_e2e.py` | Your browser E2E test(s) — Selenium starter provided, any framework accepted |
| `SUBMISSION.md` | Setup instructions, any env var changes, how to run your tests, what you would do next |

Your written test strategy can be any format you prefer — a section in `SUBMISSION.md`, a separate document, a Notion page, a structured doc link. Format is not scored.

In `SUBMISSION.md`, end with a brief note on what you would tackle next if you had more time.
