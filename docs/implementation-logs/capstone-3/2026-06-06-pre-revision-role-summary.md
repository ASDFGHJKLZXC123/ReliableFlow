# Capstone 3 — Pre-Revision Role Summary

**Date:** 2026-06-06
**Purpose:** Record what each role has done before Revision Work begins.
**State:** Core Build verified (Tesla PASS after fix iteration 2), Proof Work verified (McClintock PASS after Banach FAIL and fix iteration 1), 117 tests passing, NOT locked.

---

## 1. Pre-Build / Scope Log

**Role:** Claude Code (planning / log keeper)
**File:** `docs/implementation-logs/capstone-3/2026-06-06-capstone-3-start.md`
**Goal:** `v0.4-webhook-delivery`
**Starting commit:** `35afc27` — locked v0.3-worker-retry (80 tests, Alembic head `0002`)

### Strict scope (in scope)

- `webhook_endpoints` CRUD routes (POST/GET/list/PATCH/DELETE + `/test` route)
- `webhook_deliveries` and `webhook_delivery_attempts` tables, models, schemas
- HMAC SHA-256 signing and verification contract
- Delivery creation after eligible job completion (`create_deliveries_for_job` wired into worker success path)
- HTTP delivery service with `httpx.AsyncClient`, retry/permanent-failure classification, attempt history
- Mock receiver HMAC verification via `MOCK_RECEIVER_SECRET` env var
- Delivery list / detail / attempt history read APIs
- Alembic migration `0003` for all three webhook tables plus two indexes
- 30+ new tests targeting the above; retain all 80 existing tests

### Out of scope

Async dispatcher poller (delivery dispatch loop), replay/dead-letter requeue endpoint, exactly-once guarantee, concurrent delivery load test, live-DB migration run, scheduler/cron, admin dashboard, CI/CD, rate limiting, `scheduled_jobs` migration.

### Known risks noted at scope time

- No live DB in test suite; `FOR UPDATE SKIP LOCKED` concurrency deferred to Capstone 6.
- Exactly-once delivery must not be claimed; retry-safe, traceable delivery is the correct claim.
- Raw webhook secret must not appear in logs, test output, API responses after creation, or implementation/verification logs.
- `webhook.send` as a dispatched job type was proposed work — `email.mock_send` and `report.generate` remain the only default handlers; any wiring must be documented.
- URL validation must use existing `reliableflow_env` setting; no new settings flag required unless warranted by implementation.

### Verification chain

| Verifier | Result | Iteration |
|---|---|---|
| Raman | FAIL | reviewed initial scope log |
| Claude Code | fix iteration 1 | addressed Raman findings (7 corrections) |
| Claude Code | fix iteration 2 | addressed Lead/Integrator review (2 corrections) |
| Ptolemy | PASS | accepted scope log after fix iterations |

**Raman FAIL findings addressed:** removed false git tag claim; corrected canonical transition authority to `transitions.py`; corrected worker concurrency coverage claim (mocked AsyncMock, not live DB); marked `webhook.send` as proposed work; removed nonexistent localhost flag requirement; added `/test` route as in-scope; clarified raw secret storage as deliberate design.

**Fix iteration 2 corrections:** replaced false "integration tests against real test DB" wording with accurate "unit tests/mocked AsyncMock sessions" wording; replaced "before tagging v0.4" with "before locking release label/deliverable v0.4" consistent with repo convention.

---

## 2. Core Build (Claude Code)

**Log:** `docs/implementation-logs/capstone-3/2026-06-06-claude-code-core-build.md`

### Implemented artifacts

#### Models and migration

| File | Action |
|---|---|
| `app/models/webhook.py` | Created — `WebhookEndpoint`, `WebhookDelivery`, `WebhookDeliveryAttempt` SQLAlchemy models |
| `app/models/__init__.py` | Modified — added webhook model exports so Alembic and `Base.metadata` register the tables |
| `app/models/job.py` | Modified — added `webhook_deliveries` back-reference relationship |
| `app/models/workspace.py` | Modified — added `webhook_endpoints` and `webhook_deliveries` back-reference relationships |
| `alembic/versions/0003_capstone3_webhook.py` | Created — three CREATE TABLE statements; indexes `idx_webhook_deliveries_ready` and `idx_webhook_deliveries_workspace_status`; no destructive ops |

#### Schemas

| File | Action |
|---|---|
| `app/schemas/webhook.py` | Created — all endpoint / delivery / attempt Pydantic schemas including masked secret read |

#### Endpoint routes

| File | Action |
|---|---|
| `app/api/routes/webhook_endpoints.py` | Created — POST/GET/list/PATCH/DELETE + `/test` routes under X-Api-Key workspace auth |
| `app/api/routes/webhook_deliveries.py` | Created — list / detail / attempts read routes |
| `app/main.py` | Modified — registered both new routers |

#### Delivery service

| File | Action |
|---|---|
| `app/services/webhook_delivery_service.py` | Created — `generate_hmac_secret`, `sign_payload`, `verify_signature`, `classify_response`, `classify_exception`, `deliver_webhook`, `create_deliveries_for_job`; Retry-After header parsing for 429 |

#### Worker integration

| File | Action |
|---|---|
| `app/services/worker.py` | Modified — `process_job_once` calls `create_deliveries_for_job` on job success; `create_deliveries_for_job` adds rows without calling `db.commit()` (transaction owned by `process_job_once`) |

#### Mock receiver

| File | Action |
|---|---|
| `mock_receiver/app.py` | Modified — HMAC signature extraction and verification using `MOCK_RECEIVER_SECRET` env var; returns 200 on valid signature, 400 on invalid |

#### Tests

| File | Action |
|---|---|
| `tests/test_webhooks.py` | Created — 37 tests (33 initial + 4 from fix iteration 1) covering endpoint CRUD, HMAC round-trip, classify_response/exception, deliver_webhook success/retry/dead_letter/permanent-failure, mock receiver valid/invalid signature, delivery list/detail/attempts APIs, worker delivery wiring, endpoint filtering, Retry-After, attempt-history field-level assertions |
| `tests/test_worker.py` | Modified — added `workspace_id`/`payload` fields to `_make_job`; added autouse fixture to patch `create_deliveries_for_job` so existing worker tests are not broken by the new wiring |

### Fix iterations

- **Iteration 1 (Godel FAIL):** wired `process_job_once` → `create_deliveries_for_job`; exported webhook models from `app/models/__init__.py`; added Retry-After parsing for 429; added 4 new tests (worker wiring, endpoint filtering, Retry-After, attempt-history fields); corrected log from premature PASS claim.
- **Iteration 2 (Confucius FAIL):** removed `await db.commit()` from `create_deliveries_for_job` to fix transaction boundary blocker; fixed F841 lint in test; strengthened endpoint-filtering test with SQL query inspection and commit assertion; strengthened worker success-path test with full argument and payload assertions.

### Verification chain

| Verifier | Result | Iteration |
|---|---|---|
| Godel | FAIL | initial build |
| Claude Code | fix iteration 1 | addressed Godel findings |
| Confucius | FAIL | after fix iteration 1 |
| Claude Code | fix iteration 2 | addressed Confucius findings |
| Tesla | PASS | after fix iteration 2 |

---

## 3. Proof Work (Claude Code)

**Log:** `docs/implementation-logs/capstone-3/2026-06-06-claude-code-proof-work.md`

Proof Work made no changes to app source code, tests, migrations, schemas, services, routes, mock receiver, pyproject.toml, or lock files. Changes were documentation only.

| File | Change |
|---|---|
| `docs/api_examples.md` | Added Capstone 3 section with webhook route curl examples and full proof command sequence |
| `README.md` | Updated status (Core Build verified, Proof Work complete), test count to 117, milestones table; v0.4 not locked |
| `docs/architecture.md` | Added webhook models, routes, delivery service, HMAC request headers; added caveats for dispatcher deferral and no live HTTP proof |
| `docs/capstone_status.md` | Marked Capstone 3 as In Progress — Core Build verified (Tesla PASS), Proof Work complete, NOT locked |
| `docs/implementation-logs/capstone-3/2026-06-06-claude-code-proof-work.md` | Created this log |

### Verification chain

| Verifier | Result | Notes |
|---|---|---|
| Banach | FAIL | initial Proof Work |
| Claude Code | fix iteration 1 | addressed Banach findings (3 corrections) |
| McClintock | PASS | after fix iteration 1 |

**Banach FAIL findings addressed:**
1. Replaced all `send_delivery` references with `deliver_webhook` (the actual export from `webhook_delivery_service.py`) across proof-work log, `docs/architecture.md`, and `docs/capstone_status.md`.
2. Corrected raw webhook secret format: `generate_hmac_secret` returns 64 plain hex chars with no `rf_whsec_` prefix. Updated raw-secret examples in `docs/api_examples.md` and HMAC key description in `docs/architecture.md`. Masked read examples (`rf_whsec_***`) were unchanged because the route returns that mask.
3. Corrected mock receiver test coverage wording: tests cover valid and invalid HMAC cases in-process via `ASGITransport` — no live HTTP receiver proof. Updated wording in proof-work log, `docs/architecture.md`, and `docs/capstone_status.md`.

---

## 4. Orchestrator / Lead

The Lead/Integrator coordinated all Claude Code roles and sub-agent verifications under the CLAUDE.md workflow:

- Assigned Pre-Build Scope Log to Claude Code; commissioned Raman (FAIL) and Ptolemy (PASS) as verifiers; incorporated Fix Iterations 1 and 2 between verifiers.
- Assigned Core Build to Claude Code implementer; ran max-3 fix-loop (Godel FAIL → fix 1 → Confucius FAIL → fix 2 → Tesla PASS).
- Assigned Proof Work to Claude Code docs role; ran Banach (FAIL) → fix iteration 1 → McClintock (PASS).
- Enforced scope discipline: no feature work during verification passes, no early lock, no skipped tests or lint.

---

## 5. Verified Command Results

| Command | Result | Verified by |
|---|---|---|
| `make lint` | PASS — All checks passed (0 errors) | Tesla, also repeated through Proof Work |
| `make test` | PASS — 117 passed | Tesla (Core Build fix iteration 2); McClintock (Proof Work) |
| `uv lock --check` | PASS — Resolved 34 packages, no changes needed | Tesla |
| `uv run alembic heads` | PASS — single head `0003` | Tesla |
| `uv run alembic upgrade head --sql` | PASS — DDL for `webhook_endpoints`, `webhook_deliveries`, `webhook_delivery_attempts`; two indexes; no destructive ops | Tesla |
| Import checks (webhook models, schemas, service, routes) | PASS | Tesla |

---

## 6. Known Caveats and Non-Blocking Deferrals

- **No live DB.** The suite uses mocked/faked DB sessions and in-process ASGITransport; no live-PostgreSQL integration test run and no live HTTP proof.
- **No live HTTP receiver proof.** Mock receiver HMAC verification is covered in-process via `ASGITransport`. No network-level HTTP call to a running mock receiver was made.
- **No async dispatcher poller.** `deliver_webhook` is implemented and tested but not wired into a background polling loop. Deliveries are created and stored; they are not dispatched automatically. Dispatcher deferred to Capstone 4.
- **No replay / dead-letter requeue endpoint.** `POST /api/v1/webhook-deliveries/{delivery_id}/replay` deferred to Capstone 4 per scope.
- **Exactly-once delivery not claimed.** ReliableFlow targets retry-safe, traceable webhook delivery. A delivery can succeed at the receiver before ReliableFlow records success; retries after a crash may cause duplicates.
- **No `webhook.send` DEFAULT_HANDLERS claim.** Worker `DEFAULT_HANDLERS` remains `email.mock_send` and `report.generate` only. `create_deliveries_for_job` is called as a side effect of job success, not via a `webhook.send` job type.
- **`FOR UPDATE SKIP LOCKED` concurrency proof** remains deferred from Capstone 2 to Capstone 6.
- **Migration DDL verified offline only** (`alembic upgrade head --sql`). No live-DB migration was run.

---

## 7. Revision Work Candidate Checklist

The following items should be inspected before Portfolio Work. None are confirmed changes.

1. **Stale status / lock wording in docs** — Scan `README.md`, `docs/capstone_status.md`, and `docs/architecture.md` for any language that says "complete", "locked", or "v0.4" without a qualifier. All current state should say "Not locked — awaiting Revision Work and final lock gate."

2. **Naming consistency: `deliver_webhook` vs `send_delivery`** — Banach found `send_delivery` references in docs; fix iteration 1 replaced them. Verify no residual `send_delivery` references remain in any documentation, comment, or test string. Canonical function name is `deliver_webhook`.

3. **Raw secret format and masked read wording** — Banach found incorrect `rf_whsec_` prefix claim. Verify all docs and code examples correctly state that `generate_hmac_secret` returns 64 plain hex chars (no prefix), and that masked read form (`rf_whsec_***`) is only returned by list/detail routes, not the creation response.

4. **Transaction boundary around `create_deliveries_for_job`** — Confucius found an internal `db.commit()` that stole the transaction from `process_job_once`. Fix iteration 2 removed it. Verify `webhook_delivery_service.py` contains no `db.commit()` or `db.rollback()` call and that `process_job_once` owns the single final commit.

5. **Route docs and OpenAPI registration** — Verify both routers are mounted in `app/main.py` with correct prefixes and tags. Confirm `docs/api_examples.md` route paths match the actual router prefixes.

6. **Non-ASCII dashes in edited source** — Check `app/services/worker.py` and `app/services/webhook_delivery_service.py` (the two service files most edited across fix iterations) for any non-ASCII em-dash or en-dash characters introduced by copy-paste from markdown into code comments.

7. **Minimal cleanup before Portfolio Work** — Decide whether any of the above require a code change before Portfolio Work begins. If yes, keep changes minimal and re-run `make lint`, `make test`, `uv lock --check` before accepting.

---

## 8. Current State

| Item | State |
|---|---|
| Pre-Build Scope Log | Complete — Ptolemy PASS |
| Core Build | Complete — Tesla PASS (fix iteration 2) |
| Proof Work | Complete — McClintock PASS (fix iteration 1) |
| Tests passing | 117 |
| Lint | Clean |
| Lock file | Consistent (`uv lock --check` PASS) |
| Alembic head | Single — `0003` |
| Tag / lock | NOT locked (v0.4-webhook-delivery not yet cut) |
| Remaining passes | Revision Work → Portfolio Work → final lock gate |

The implementation is functional and verified. Revision Work may tighten, clarify, or correct aspects identified in the caveats and candidates above without adding new feature scope.

---

**Log type:** Pre-revision role summary
**Author:** Claude Code (log keeper)
**Next step:** Lead/Integrator assigns Revision Work
