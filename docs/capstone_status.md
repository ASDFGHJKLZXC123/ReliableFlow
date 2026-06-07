# ReliableFlow — Capstone Status

| Capstone | Scope | Status |
|---|---|---|
| 0 | API foundation: FastAPI, health endpoints (`/health/live`, `/health/ready`), Postgres + Redis connectivity checks, Alembic skeleton, Docker Compose backing services, Makefile, `.env.example`, project tooling | ✅ Complete |
| 1 | Workspace + API-key auth, `jobs` / `job_attempts` tables, job API (create / list / detail), idempotency, centralized job state machine, 45 tests, seed scripts, proof docs | ✅ Complete / locked (v0.2-job-api) |
| 2 | Worker service, PostgreSQL row-lock job claiming, retry/backoff, dead-letter queue, stuck-job recovery, worker/retry unit tests | ✅ Complete / locked (v0.3-worker-retry) |
| 3 | Webhook endpoint CRUD, signed webhook delivery (HMAC SHA-256), delivery attempt history, retryable vs. permanent failure logic, mock receiver HMAC verification, contract tests | ✅ Complete / locked (v0.4-webhook-delivery) — final lock-gate passed (Aristotle PASS, 2026-06-06) |
| 4 | Idempotency race hardening (IntegrityError recovery against existing partial unique index, concurrency tests), explicit cross-workspace tenant isolation tests, API-key auth docs | ✅ Complete / locked (v0.5-saas-hardening, 2026-06-07) -- final independent lock-gate passed (Mill PASS, 2026-06-07) |
| 5 | Scheduler + dead-letter replay: scheduled_jobs table/model, schedule CRUD API (POST/GET/PATCH/DELETE /api/v1/schedules), scheduler poll loop (app/scheduler/main.py), duplicate prevention via idempotency key (schedule_id + ':' + scheduled_run_time), dead-letter job replay (GET /api/v1/dead-letter/jobs + POST /api/v1/dead-letter/jobs/{job_id}/replay), dead-letter webhook replay (GET /api/v1/dead-letter/webhooks + POST /api/v1/dead-letter/webhooks/{delivery_id}/replay), audit_events table for replay and scheduler-create actions | ✅ Complete / locked (v0.6-scheduler-replay, 2026-06-07) -- final independent lock-gate passed (Franklin PASS, 2026-06-07); no git tag |
| 6 | Observability (request_id middleware, structured JSON logs, GET /api/v1/metrics/summary, debugging writeups: duplicate_webhook_delivery / stuck_job_recovery / tenant_isolation_bug), Dockerfile + Docker Compose finalization (all services), GitHub Actions CI (lint / test / Docker build), README badges, architecture diagram, demo script, portfolio polish | ⬜ Planned |

---

## Capstone 0 Completion Notes

- Audit date: 2026-06-06
- Verified by independent sub-agent review against `BUILDING_PLAN.md` and `README.md`.
- `app/` has foundation package scaffolding: `__init__.py`, `main.py`, health endpoints. Model files, service modules, and Alembic migration version files were not implemented at Capstone 0.
- `worker` and `scheduler` Compose service definitions are placeholders; they start and exit immediately.
- `mock_receiver/app.py` and original `scripts/seed.py` / `scripts/create_api_key.py` were non-functional stubs at Capstone 0.

---

## Capstone 1 Lock Notes

- Core Build date: 2026-06-06
- Proof Work date: 2026-06-06
- Revision Work date: 2026-06-06
- Portfolio Work date: 2026-06-06
- Lock date: 2026-06-06
- Status: **LOCKED — v0.2-job-api**

### Final lock-gate command results (Kant)

| Command | Result |
|---------|--------|
| `make lint` | PASS |
| `make test` | PASS — 45 passed |
| `uv lock --check` | PASS |
| `uv run alembic heads` | PASS — `0001` is head |
| `uv run alembic upgrade head --sql` | PASS — DDL printed for all four tables |
| import check (`job_status`, `transitions`) | PASS |

### Verifier chain

| Verifier | Role | Outcome |
|----------|------|---------|
| Tesla | Core Build final | PASS |
| Dirac | Proof Work | PASS |
| Hume | Revision Work | PASS |
| Russell | Portfolio Work | PASS |
| Kant | Final lock-gate | PASS |

### Known caveats (non-blocking)

- No live-DB integration test. All 45 tests mock the database session. Migration DDL verified offline via `alembic upgrade head --sql` only. Constraint behavior (partial unique index, PostgreSQL enum type) unconfirmed against a live database. Planned for Capstone 2.
- Idempotency duplicate check is not atomic under concurrent requests. Race-condition hardening deferred to Capstone 4.
- `app/services/job_status.py` compatibility re-export has no callers at Capstone 1 scope; safe to remove in a later capstone.

### Auth
- `workspaces` and `api_keys` ORM models; Alembic migration `0001_capstone1_core.py`.
- SHA-256 key hashing; raw key shown once on creation, never stored.
- `X-Api-Key` header auth; missing/invalid/revoked keys return 401.

### Job API
- `jobs` table with `job_type`, `payload`, `idempotency_key`, `status` enum, `workspace_id` FK.
- `job_attempts` table created in migration; worker population deferred to Capstone 2.
- `POST /api/v1/jobs` (201 create; 200 on idempotency match), `GET /api/v1/jobs` (with `?status=` filter), `GET /api/v1/jobs/{job_id}` (404 on miss).
- Pydantic v2 schemas with payload non-empty and `idempotency_key ≤ 255 chars` validation.

### Idempotency
- Application-layer check + partial unique index on `(workspace_id, idempotency_key)`.
- Not atomic under concurrent duplicate requests; hardening is Capstone 4.

### Transition policy
- `app/services/transitions.py`: `VALID_TRANSITIONS` + `is_valid_transition` (canonical source).
- `app/services/job_status.py`: compatibility re-export only, no duplicate logic.
- 16 parametrized transition tests cover valid and invalid transitions.

### Tests
- 45 total: 8 auth + 17 jobs + 16 transitions + 4 health.
- All tests mock the database session. No live-DB integration test at Capstone 1.
- Live-DB verification (migration DDL, unique index, enum type) deferred to Capstone 2.

### Scripts
- `scripts/seed.py` — idempotent; creates `demo` workspace, prints raw key once.
- `scripts/create_api_key.py` — creates additional API keys for an existing workspace.

### Known remaining concern
- No live-DB integration test. Migration DDL was verified offline via `alembic upgrade head --sql`. Constraint behavior (partial unique index, PostgreSQL enum type) is not confirmed against a live database until Capstone 2.

---

## Capstone 2 In-Progress Notes

- Core Build date: 2026-06-06
- Proof Work date: 2026-06-06
- Revision Work date: 2026-06-06
- Portfolio Work date: 2026-06-06
- Lock date: 2026-06-06
- Status: **LOCKED — v0.3-worker-retry**

### Final lock-gate command results (Halley)

| Command | Result |
|---------|--------|
| `make lint` | PASS |
| `make test` | PASS — 80 passed |
| `uv lock --check` | PASS |
| `uv run alembic heads` | PASS — single head `0002` |
| `uv run alembic upgrade head --sql` | PASS — offline DDL printed for all Capstone 2 columns and indexes |
| import checks (retry / worker / transitions / job_status / workers.main) | PASS |

### Core Build verifier command results (Dewey)

| Command | Result |
|---|---|
| `make lint` | PASS |
| `make test` | PASS — 80 passed |
| `uv lock --check` | PASS |
| `uv run alembic heads` | PASS — single head `0002` |
| `uv run alembic upgrade head --sql` | PASS — offline DDL with new columns and indexes |
| import checks (retry / worker / transitions / job_status / workers.main) | PASS |

### What was implemented

- `app/services/retry.py` — pure retry/backoff functions
- `app/services/worker.py` — `claim_next_job`, `process_job_once`, `recover_stuck_jobs`, `WorkerConfig`
- `app/workers/main.py` — async poll loop with SIGTERM/SIGINT graceful shutdown
- `app/services/transitions.py` — added `running→pending`, `failed→pending`, `apply_transition`
- `app/services/job_status.py` — re-exported new symbols
- `app/models/job.py` — 7 new columns + `idx_jobs_ready` index
- `alembic/versions/0002_capstone2_worker_retry.py` — migration chained from `0001`
- `tests/test_retry.py` (14 tests), `tests/test_worker.py` (20 tests)

### Known non-blocking caveats

- No live-DB row-lock proof; `AsyncMock` sessions only. Deferred to Capstone 6.
- **Offline migration SQL only.** Migration DDL verified via `alembic upgrade head --sql`; no live-DB migration was run. Constraint and index behavior against a running PostgreSQL instance is not confirmed until a live-DB test environment exists.
- Recovery (`recover_stuck_jobs`) does not charge an attempt against `attempt_count`. Intentional per scope spec.
- Default job handlers (`email.mock_send`, `report.generate`) are no-ops; real dispatch is future work.

### Final lock-gate

Final lock-gate complete — Halley PASS. Capstone 2 locked as v0.3-worker-retry on 2026-06-06.

---

## Capstone 3 In-Progress Notes

- Core Build date: 2026-06-06
- Core Build verifier: Tesla PASS (fix iteration 2)
- Proof Work date: 2026-06-06
- Revision Work date: 2026-06-06
- Portfolio Work date: 2026-06-06
- Lock date: 2026-06-06
- Final lock-gate verifier: Aristotle PASS (2026-06-06)
- Status: **LOCKED — v0.4-webhook-delivery**

### Core Build verifier command results (Tesla — fix iteration 2)

| Command | Result |
|---|---|
| `make lint` | PASS |
| `make test` | PASS — 117 passed |
| `uv lock --check` | PASS |
| `uv run alembic heads` | PASS — single head `0003` |
| `uv run alembic upgrade head --sql` | PASS — offline DDL for `webhook_endpoints`, `webhook_deliveries`, `webhook_delivery_attempts` |
| import checks (webhook models / routes / service) | PASS |

### What was implemented

- `app/models/webhook.py` — `WebhookEndpoint`, `WebhookDelivery`, `WebhookDeliveryAttempt` models
- `app/schemas/webhook.py` — Pydantic v2 schemas for all webhook types
- `app/services/webhook_delivery_service.py` — HMAC signing, verification, response classification, `deliver_webhook`
- `app/api/routes/webhook_endpoints.py` — CRUD + test-fire routes
- `app/api/routes/webhook_deliveries.py` — delivery list/detail/attempts routes
- `alembic/versions/0003_capstone3_webhook.py` — migration chained from `0002`
- `tests/test_webhooks.py` — 37 new tests (117 total)
- `mock_receiver/app.py` — updated to verify HMAC signatures
- `app/models/__init__.py`, `app/main.py` — webhook models registered and routers mounted

### Final lock-gate command results

| Command | Result |
|---------|--------|
| `git status --short` | PASS — all Capstone 3 staged files present |
| `git diff --cached --check` | PASS — exit 0, no whitespace errors |
| `git diff --check` | PASS — exit 0, no whitespace errors |
| `make lint` | PASS — `All checks passed!` |
| `make test` | PASS — 117 passed |
| `uv lock --check` | PASS — lock file consistent |
| `uv run alembic heads` | PASS — single head `0003` |
| `uv run alembic upgrade head --sql` | PASS — offline DDL for all three Capstone 3 tables; migration chained `0002 → 0003` |
| import checks (webhook models / schemas / routes / services / `process_job_once`) | PASS |

### Verifier chain

| Pass | Verifier | Outcome |
|------|----------|---------|
| Scope / Pre-Build | Raman | FAIL |
| Scope / Pre-Build fix | Claude | — |
| Scope / Pre-Build | Ptolemy | PASS |
| Core Build | Godel | FAIL |
| Core Build fix 1 | Claude | — |
| Core Build | Confucius | FAIL |
| Core Build fix 2 | Claude | — |
| Core Build final | Tesla | PASS |
| Proof Work | Banach | FAIL |
| Proof Work fix 1 | Claude | — |
| Proof Work | McClintock | PASS |
| Pre-Revision Summary | Agent `019ea0cf-d936-7930-b00f-aba0ccf99f33` (Halley) | PASS |
| Revision Work | Ohm | Exceeded scope — not a clean PASS |
| Revision Work / Portfolio | Ampere | FAIL — final-state audit; reconciliation fix iteration 1 applied |
| Revision Work / Portfolio | Leibniz | FAIL — wording overclaims; fix iteration 2 applied |
| Revision Work / Portfolio | Pasteur | PASS (fix iteration 2) |
| Final lock-gate documentation | Claude Code (lock pass) | Lock docs written; no source modified |
| Final lock-gate independent verification | Descartes | FAIL — README misattributed final lock-gate to Pasteur; lock-doc fix iteration 1 applied |
| Final lock-gate independent verification | Curie | FAIL — stale wording in lock log and capstone_status; lock-doc fix iteration 3 applied |
| Final lock-gate independent verification | Aristotle | PASS (fix iteration 3) — final independent lock-gate PASS; Capstone 3 locked |

### Known non-blocking caveats

- The suite uses mocked/faked DB sessions and in-process ASGITransport; no live-DB or live-HTTP integration test.
- No async dispatcher poller wired; deliveries are created and stored but not dispatched automatically.
- No replay or dead-letter re-queue endpoint in this capstone.
- Migration DDL verified offline only; no live-DB migration was run.
- `mock_receiver/app.py` HMAC verification is covered in-process via `ASGITransport` (valid and invalid signature cases). No live HTTP receiver proof.
- Exactly-once delivery is not claimed; ReliableFlow targets retry-safe, idempotent delivery.
- `DEFAULT_HANDLERS` does not include `webhook.send`; `create_deliveries_for_job` is called as a `process_job_once` side effect, not through the handler registry.
- Raw webhook secret is a plain 64-char hex string on endpoint creation; masked as `rf_whsec_***` on reads.
- `deliver_webhook` is the canonical dispatch function name.
- `FOR UPDATE SKIP LOCKED` live-DB concurrency proof remains deferred to Capstone 6.

---

## Capstone 4 Notes

- Pre-Build scope date: 2026-06-07
- Core Build date: 2026-06-07
- Core Build verifier: Parfit PASS (fix iteration 2, after Gauss/Sagan fix loop)
- Proof Work date: 2026-06-07
- Proof Work verifier: Hypatia PASS (fix iteration 3, after Singer/Chandrasekhar fix loop)
- Pre-Revision Summary verifier: Harvey PASS
- Revision Work date: 2026-06-07
- Revision Work verifier: Dewey PASS
- Portfolio Work date: 2026-06-07
- Portfolio Work verifier: Peirce PASS (fix iteration 3, after Locke/Boole fix loop)
- Lock-gate documentation pass: 2026-06-07
- Final independent lock-gate verifier: Mill PASS (2026-06-07)
- Lock date: 2026-06-07
- Status: **LOCKED -- v0.5-saas-hardening**
- Release label: **v0.5-saas-hardening** (no git tag created; lock commit boundary only)

### Baseline (existing, not new work)

workspaces, api_keys, SHA-256 key hashing, `X-Api-Key` header auth, `workspace_id` on jobs and
webhooks, tenant filtering on all job/webhook queries, application-layer idempotency check,
partial unique index on `(workspace_id, idempotency_key)`.

### Scoped deliverables

1. **Atomic idempotent job create** — harden application-layer read-then-write with
   `IntegrityError` recovery against the existing partial unique index
   `(workspace_id, idempotency_key)`: on conflict, rollback and tenant-scoped re-fetch return
   the existing row as 200, so concurrent duplicate requests never return 500.
   (`INSERT … ON CONFLICT` was a candidate option considered in Pre-Build planning but was not
   what Core Build implemented.)
2. **Cross-workspace tenant isolation tests** — explicit two-workspace test module covering
   all job and webhook routes.
3. **API-key auth docs** — `docs/api_key_auth.md` documenting `X-Api-Key` contract, rationale
   for keeping it vs. Bearer, and 401 behavior.

### Auth contract

`X-Api-Key` is kept for backward compatibility. `Authorization: Bearer` alias is not added in
Capstone 4. Original workflow doc's Bearer format is noted as a deliberate divergence.

### Deferrals out of Capstone 4

- Scheduler / cron / recurring jobs → Capstone 5
- `audit_events` table → Capstone 5/6
- Rate-limit middleware/placeholder → Capstone 5/6
- Bearer alias → future capstone if chosen
- Live-DB concurrency proof → Capstone 6

### Core Build deliverables (complete)

1. **Atomic idempotency hardening** — `app/api/routes/jobs.py` wraps commit in `IntegrityError`
   catch; on conflict: rollback, re-fetch existing row, return 200. Application-layer pre-check
   retained for the common (non-concurrent) case.
2. **Tenant isolation tests** — `tests/test_tenant_isolation.py` (11 tests): asserts
   `workspace_id` in all query WHERE clauses and that cross-workspace access returns 404/empty.
3. **API-key auth docs** — `docs/api_key_auth.md` documents `X-Api-Key` contract, key format,
   hashed storage, revocation, 401 cases, and rationale for not switching to Bearer.

### Core Build test count

130 total (117 baseline + 2 new idempotency + 11 new tenant isolation).

### Core Build command results

| Command | Result |
|---------|--------|
| `git diff --cached --check` | PASS |
| `git diff --check` | PASS |
| `make lint` | PASS — `All checks passed!` |
| `make test` | PASS — 130 passed |
| `uv lock --check` | PASS |
| `uv run alembic heads` | PASS — single head `0003` (no new migration needed) |
| `uv run alembic upgrade head --sql` | PASS — offline DDL printed; no schema changes since Capstone 3 (run during fix iteration 1) |

### Core Build caveats

- IntegrityError recovery path is mocked; true live-DB concurrency proof deferred to Capstone 6.
- No new migration: partial unique index on `(workspace_id, idempotency_key)` was already in `0001`.
- Revision Work, Portfolio Work, and final lock-gate remain outstanding.

### Proof Work command results

| Command | Result |
|---------|--------|
| `git diff --cached --check` | PASS |
| `git diff --check` | PASS |
| `make lint` | PASS -- `All checks passed!` |
| `make test` | PASS -- 130 passed |
| `uv lock --check` | PASS |
| `uv run alembic heads` | PASS -- single head `0003` |
| `uv run alembic upgrade head --sql` | PASS -- offline DDL for all tables through `0003`; no schema changes in Capstone 4 |
| `uv run pytest tests/test_jobs.py tests/test_tenant_isolation.py` | PASS -- 31 passed |

### Proof Work caveats

- Live-DB concurrency proof remains deferred to Capstone 6; IntegrityError path is mocked only.
- Tenant isolation tests verify query shape and route behavior via mocked sessions; no live two-workspace proof.
- Migration DDL verified offline only.

### Revision Work command results

| Command | Result |
|---------|--------|
| `git diff --cached --check` | PASS -- exit 0 |
| `git diff --check` | PASS -- exit 0 |
| `make lint` | PASS -- All checks passed! |
| `make test` | PASS -- 130 passed |
| `uv lock --check` | PASS |
| `uv run alembic heads` | PASS -- single head `0003` |
| `uv run alembic upgrade head --sql` | PASS -- offline DDL for all tables through `0003` |
| `uv run pytest tests/test_jobs.py tests/test_tenant_isolation.py` | PASS -- 31 passed |

### Revision Work caveats

- Non-ASCII punctuation in new Capstone 4 log files normalized to ASCII (em-dash -> --, arrow -> ->, ellipsis -> ...).
- `app/services/job_status.py` removal deferred: a documented import check example in `docs/api_examples.md` and historical lock-gate records in `docs/capstone_status.md` reference the module; updating those would touch locked-capstone historical records. Deferred to a future cleanup capstone.
- No source, test, migration, or config files changed in this pass.

### Portfolio Work command results

| Command | Result |
|---------|--------|
| `git diff --cached --check` | PASS -- exit 0 |
| `git diff --check` | PASS -- exit 0 |
| `make lint` | PASS -- All checks passed! |
| `make test` | PASS -- 130 passed |
| `uv lock --check` | PASS |
| `uv run alembic heads` | PASS -- single head `0003` |
| `uv run alembic upgrade head --sql` | PASS -- offline DDL for all tables through `0003` |
| `uv run pytest tests/test_jobs.py tests/test_tenant_isolation.py` | PASS -- 31 passed (20 job + 11 tenant) |

### Portfolio Work caveats

- No source, test, migration, or config files changed in this pass (docs only).
- IntegrityError recovery path is mocked; live-DB concurrency proof deferred to Capstone 6.
- Tenant isolation tests verify query shape via mocked sessions; no live two-workspace proof.
- No `ON CONFLICT` clause implemented.
- No Bearer alias added.
- Capstone 4 is LOCKED as v0.5-saas-hardening; final independent lock-gate passed (Mill PASS, 2026-06-07). (This bullet recorded the state at time of Portfolio Work pass; lock completed in the subsequent lock-gate documentation pass.)

### Lock-gate documentation pass command results (2026-06-07)

| Command | Result |
|---------|--------|
| `git diff --cached --check` | PASS -- exit 0 |
| `git diff --check` | PASS -- exit 0 |
| `make lint` | PASS -- All checks passed! |
| `make test` | PASS -- 130 passed |
| `uv lock --check` | PASS |
| `uv run alembic heads` | PASS -- single head `0003` |
| `uv run alembic upgrade head --sql` | PASS -- offline DDL for all tables through `0003` |
| `uv run pytest tests/test_jobs.py tests/test_tenant_isolation.py` | PASS -- 31 passed (20 job + 11 tenant) |

No source, test, migration, config, pyproject, or uv.lock files were touched in this pass.

### Lock-gate documentation pass caveats

- Final independent lock-gate: Mill PASS (2026-06-07). Capstone 4 LOCKED as v0.5-saas-hardening.
- No git tag created; v0.5-saas-hardening is a release label / lock commit boundary only.
- IntegrityError recovery is mocked only; no live-DB concurrency proof.
- Tenant isolation tests verify query shape via mocked sessions; no live two-workspace proof.
- No `ON CONFLICT` clause, no Bearer alias, no scheduler/audit/rate-limit, no new migration.

### Implementation logs

- `docs/implementation-logs/capstone-4/2026-06-07-capstone-4-start.md` (Pre-Build)
- `docs/implementation-logs/capstone-4/2026-06-07-claude-code-core-build.md` (Core Build)
- `docs/implementation-logs/capstone-4/2026-06-07-claude-code-proof-work.md` (Proof Work)
- `docs/implementation-logs/capstone-4/2026-06-07-pre-revision-role-summary.md` (Pre-Revision Summary)
- `docs/implementation-logs/capstone-4/2026-06-07-claude-code-revision-work.md` (Revision Work)
- `docs/implementation-logs/capstone-4/2026-06-07-claude-code-portfolio-work.md` (Portfolio Work)
- `docs/implementation-logs/capstone-4/2026-06-07-capstone-4-lock.md` (Lock-gate documentation pass)

---

## Capstone 5 Core Build In-Progress Notes

- Core Build date: 2026-06-07
- Implementation log: `docs/implementation-logs/capstone-5/2026-06-07-claude-code-core-build.md`
- Status: **Core Build complete -- independent verification PASS (Newton)**

### Core Build test count

171 total. Breakdown: 130 baseline (Capstone 4 lock) + 39 targeted new route/service tests (13 schedule-CRUD + 12 scheduler-service + 14 dead-letter) + 2 tests added to existing transition/worker files = 171. Net new Capstone 5 tests: 41.

### Core Build command results

| Command | Result |
|---------|--------|
| `git diff --check` | PASS -- exit 0 |
| `make lint` | PASS -- All checks passed! |
| `make test` | PASS -- 171 passed |
| `uv lock --check` | PASS |
| `uv run alembic heads` | PASS -- single head `0004` |
| `uv run alembic upgrade head --sql` | PASS -- DDL for scheduled_jobs and audit_events |
| import checks | PASS -- ScheduledJob, AuditEvent, schedule router, dead-letter router, scheduler service |

### Core Build decisions

- `dead_letter -> pending` added to VALID_TRANSITIONS (required for replay; pre-build incorrectly assumed it was already there).
- Webhook replay resets attempt_count to 0 (full retry budget; continuing from exhausted count would risk immediate re-dead-lettering).
- next_run_at computed from scheduled_run_time (not now()) to prevent drift; invariant tested.
- actor_id=None for replay audit events (require_workspace returns Workspace, not APIKey; getting api_key UUID would require a new dependency -- deferred to Capstone 6 if needed).

---

## Capstone 5 Proof Work Notes

- Proof Work date: 2026-06-07
- Implementation log: `docs/implementation-logs/capstone-5/2026-06-07-claude-code-proof-work.md`
- Demo flow script: `scripts/capstone5_demo_flow.sh`
- Proof Work independent verification: Kuhn FAIL -- Claude fix iteration 1 -- Copernicus PASS (2026-06-07)
- Pre-Revision Summary log: `docs/implementation-logs/capstone-5/2026-06-07-pre-revision-role-summary.md`
  (Mendel FAIL -- Claude Code fix iteration 1 applied -- Kepler FAIL -- Claude Code fix iteration 2 applied -- Laplace FAIL -- Claude Code fix iteration 3 applied -- Wegener PASS)
- Status: **Proof Work complete -- independent verification PASS (Copernicus) -- Pre-Revision Summary PASS (Wegener) -- Revision Work PASS (Boyle) -- Portfolio Work PASS (Socrates) -- final independent lock-gate PASS (Franklin) -- LOCKED v0.6-scheduler-replay** *(Proof Work was written 2026-06-07; status line reflects current verifier chain.)*

### Proof Work command results

| Command | Result |
|---------|--------|
| `git diff --check` | PASS -- exit 0 |
| `make lint` | PASS -- `All checks passed!` |
| `make test` | PASS -- 171 passed |
| `uv lock --check` | PASS |
| `uv run alembic heads` | PASS -- single head `0004` |
| `uv run alembic upgrade head --sql` | PASS -- DDL for `scheduled_jobs` and `audit_events` |
| `uv run pytest tests/test_schedules.py tests/test_dead_letter.py tests/test_scheduler_service.py -v` | PASS -- 39 passed |

### Proof artifacts

- `scripts/capstone5_demo_flow.sh` -- curl-based demo covering: health checks, schedule
  CRUD (POST/GET/PATCH/DELETE), scheduler idempotency key format, dead-letter job replay,
  dead-letter webhook replay, and audit_events DDL excerpt. Reads `RF_API_KEY` from env;
  no secrets committed. Requires `docker compose up` for live sections.
- 39 targeted unit/route tests (mocked) covering all Capstone 5 behaviors: schedule CRUD
  (13), dead-letter routes (14), scheduler service (12).

### Proof Work caveats

- All tests use mocked sessions. No live-DB proof; migration DDL verified offline only.
- Dead-letter and schedule endpoints not exercised against a live server in this pass.
  The demo script provides the curl sequence; live execution requires `docker compose up`.
- No async webhook dispatcher poller. Replayed deliveries return to `pending` but are
  not auto-dispatched; deferred to Capstone 6.
- actor_id=None for replay audit events; deferred to Capstone 6.
- Scheduler IntegrityError race path does not advance `next_run_at` (rollback reverts);
  re-processed on next tick. Safe but may miss one tick window on race.

---

## Capstone 5 Revision Work Notes

- Revision Work date: 2026-06-07
- Implementation log: `docs/implementation-logs/capstone-5/2026-06-07-claude-code-revision-work.md`
- Status: **Revision Work complete -- independent verification PASS (Boyle) -- Portfolio Work PASS (Socrates) -- final independent lock-gate PASS (Franklin) -- LOCKED v0.6-scheduler-replay** *(Revision Work was written 2026-06-07; status line reflects current verifier chain.)*

### What was inspected

- README.md current-state line (stale: said "Core Build complete; pending independent verification")
- README.md milestones table row 5 (stale: said "Core Build complete (171 tests), pending verification")
- docs/capstone_status.md table row 5 (stale: said "pending re-verification -- Revision Work not started")
- docs/implementation-logs/capstone-5/2026-06-07-pre-revision-role-summary.md (historical gate log -- not modified)
- scripts/capstone5_demo_flow.sh (no issues found -- no change made)
- All source, test, migration, schema, service, route, and config files (no correctness bugs found)

### What was changed

- `README.md` -- current-state line updated to reflect Newton PASS (Core Build), Copernicus PASS
  (Proof Work), Wegener PASS (Pre-Revision Summary), Revision Work complete pending independent
  verification, NOT locked. Added actor_id=None and scheduler IntegrityError race caveats to
  ongoing caveats. Milestones table row 5 updated from "Core Build complete (171 tests), pending
  verification" to "171 tests, Revision Work complete, pending independent verification, NOT locked".
- `docs/capstone_status.md` -- table row 5 updated to reflect full verifier chain: Core Build PASS
  (Newton), Proof Work PASS (Copernicus), Pre-Revision Summary PASS (Wegener), Revision Work
  complete pending independent verification, NOT locked. Revision Work Notes section added (this
  section).

### What was deliberately not changed / deferred

- No source, test, migration, schema, service, route, config, pyproject, or uv.lock files changed.
- `scripts/capstone5_demo_flow.sh` -- no bugs found; cosmetic inconsistency (not all curl calls
  print a command line) is a known caveat from Copernicus, deferred to Portfolio Work.
- Pre-Revision Summary log -- preserved as historical gate record; not modified.
- No Capstone 6 features introduced.

### Revision Work command results

| Command | Result |
|---------|--------|
| `git diff --check` | PASS -- exit 0 |
| `make lint` | PASS -- All checks passed! |
| `make test` | PASS -- 171 passed |
| `uv lock --check` | PASS |
| `uv run alembic heads` | PASS -- single head `0004` |
| `uv run alembic upgrade head --sql` | PASS -- DDL for scheduled_jobs and audit_events |
| `uv run pytest tests/test_schedules.py tests/test_dead_letter.py tests/test_scheduler_service.py -q` | PASS -- 39 passed |

### Revision Work caveats

- No source, test, migration, or config files changed in this pass (docs only).
- All caveats from Proof Work remain in force: mocked sessions only, no live-DB proof, no
  live HTTP proof, migration DDL verified offline only, no async dispatcher poller, actor_id=None
  for replay audit events, scheduler IntegrityError race may miss one tick window, no
  exactly-once guarantee.
- Revision Work is complete. Independent verification gate (Boyle PASS) recorded.

---

## Capstone 5 Portfolio Work Notes

- Portfolio Work date: 2026-06-07
- Implementation log: `docs/implementation-logs/capstone-5/2026-06-07-claude-code-portfolio-work.md`
- Status: **Portfolio Work complete -- independent verification PASS (Socrates) -- final independent lock-gate PASS (Franklin) -- LOCKED v0.6-scheduler-replay**

### What was inspected

- `docs/ReliableFlow_Build_Workflow.md` -- Portfolio Work section and Capstone 5 section
- `README.md` -- current-state line, milestones table row 5, existing Portfolio Highlights sections
- `docs/capstone_status.md` -- table row 5, Revision Work Notes section
- `docs/implementation-logs/capstone-5/2026-06-07-claude-code-revision-work.md` -- historical gate record
- `docs/implementation-logs/capstone-5/2026-06-07-claude-code-proof-work.md` -- historical gate record
- `scripts/capstone5_demo_flow.sh` -- no changes made

### What was changed

- `README.md` -- current-state line updated to "Portfolio Work complete (2026-06-07); pending independent verification; NOT locked". Added new **Portfolio Highlights (Capstone 5)** section covering: schedule CRUD + `scheduled_jobs` model, scheduler poll loop and duplicate-prevention idempotency key (`schedule_id:scheduled_run_time`), dead-letter job replay routes, dead-letter webhook replay routes, `audit_events` for scheduler-create and replay actions, 171 tests / 39 targeted Capstone 5 tests, and honest caveats. Milestones table row 5 updated from "Revision Work complete" to "Portfolio Work complete, pending independent verification, NOT locked".
- `docs/capstone_status.md` -- table row 5 status column updated to include "Revision Work PASS (Boyle) -- Portfolio Work complete, pending independent verification -- NOT locked". Portfolio Work Notes section added (this section).

### What was deliberately not changed / deferred

- No source, test, migration, schema, service, route, config, pyproject, or uv.lock files changed.
- `scripts/capstone5_demo_flow.sh` -- cosmetic inconsistency (direct curl calls outside `run()` do not print a command line) remains; noted as known caveat; no behavior change made.
- Historical revision/proof/pre-revision logs preserved intact; no status overwrite except the addendum already present in revision-work log.
- No Capstone 6 features introduced (no request_id middleware, structured JSON logs, metrics endpoint, debugging docs, Docker Compose finalization, GitHub Actions CI, architecture diagram, live-DB proof, or actor_id population).
- Not claiming Capstone 5 locked. Not creating git tags or commits.

### Portfolio Work command results

| Command | Result |
|---------|--------|
| `git diff --check` | PASS -- exit 0 |
| `make lint` | PASS -- All checks passed! |
| `make test` | PASS -- 171 passed |
| `uv lock --check` | PASS -- lock file consistent |
| `uv run alembic heads` | PASS -- single head `0004` |
| `uv run pytest tests/test_schedules.py tests/test_dead_letter.py tests/test_scheduler_service.py -q` | PASS -- 39 passed |

### Portfolio Work caveats

- No source, test, migration, or config files changed in this pass (docs only).
- All caveats from Revision Work and Proof Work remain in force: mocked sessions only, no live-DB proof, no live HTTP proof, migration DDL verified offline only, no async dispatcher poller, actor_id=None for replay audit events, scheduler IntegrityError race may miss one tick window, no exactly-once guarantee.
- Portfolio Work complete. Independent verification passed (Socrates PASS); final independent lock-gate passed (Franklin PASS). Capstone 5 is LOCKED as v0.6-scheduler-replay.

---

## Capstone 5 Lock-Gate Notes

- Lock-gate documentation pass: 2026-06-07
- Lock-gate log: `docs/implementation-logs/capstone-5/2026-06-07-capstone-5-lock.md`
- Final independent lock-gate verifier: Franklin PASS (2026-06-07)
- Lock date: 2026-06-07
- Status: **LOCKED -- v0.6-scheduler-replay**
- Git tag: none created; release label is a documentation lock-boundary label only.

### Final lock-gate command results (Franklin)

| Command | Result |
|---------|--------|
| `git diff --cached --check` | PASS |
| `git diff --check` | PASS |
| `make lint` | PASS -- `All checks passed!` |
| `make test` | PASS -- 171 passed |
| `uv lock --check` | PASS |
| `uv run alembic heads` | PASS -- single head `0004` |
| `uv run alembic upgrade head --sql` | PASS -- offline SQL through `0004`, including `scheduled_jobs` and `audit_events` |
| `uv run pytest tests/test_schedules.py tests/test_dead_letter.py tests/test_scheduler_service.py tests/test_transitions.py tests/test_worker.py -q` | PASS -- 77 passed |

### Final lock-gate caveats

- All tests use mocked/faked DB sessions and in-process ASGITransport; no live-DB or live-HTTP proof.
- Migration DDL verified offline only.
- No async webhook dispatcher poller; replayed deliveries return to `pending` but are not auto-dispatched.
- `actor_id=None` for replay audit events; key UUID extraction deferred to Capstone 6.
- Scheduler `IntegrityError` race path may retry on the next tick without advancing `next_run_at`; no exactly-once guarantee.
- Observability remains Capstone 6.
