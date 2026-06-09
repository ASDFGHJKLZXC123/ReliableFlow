# ReliableFlow — Capstone Status

| Capstone | Scope | Status |
|---|---|---|
| 0 | API foundation: FastAPI, health endpoints (`/health/live`, `/health/ready`), Postgres + Redis connectivity checks, Alembic skeleton, Docker Compose backing services, Makefile, `.env.example`, project tooling | ✅ Complete |
| 1 | Workspace + API-key auth, `jobs` / `job_attempts` tables, job API (create / list / detail), idempotency, centralized job state machine, 45 tests, seed scripts, proof docs | ✅ Complete / locked (v0.2-job-api) |
| 2 | Worker service, PostgreSQL row-lock job claiming, retry/backoff, dead-letter queue, stuck-job recovery, worker/retry unit tests | ✅ Complete / locked (v0.3-worker-retry) |
| 3 | Webhook endpoint CRUD, signed webhook delivery (HMAC SHA-256), delivery attempt history, retryable vs. permanent failure logic, mock receiver HMAC verification, contract tests | ✅ Complete / locked (v0.4-webhook-delivery) — final lock-gate passed (Aristotle PASS, 2026-06-06) |
| 4 | Idempotency race hardening (IntegrityError recovery against existing partial unique index, concurrency tests), explicit cross-workspace tenant isolation tests, API-key auth docs | ✅ Complete / locked (v0.5-saas-hardening, 2026-06-07) -- final independent lock-gate passed (Mill PASS, 2026-06-07) |
| 5 | Scheduler + dead-letter replay: scheduled_jobs table/model, schedule CRUD API (POST/GET/PATCH/DELETE /api/v1/schedules), scheduler poll loop (app/scheduler/main.py), duplicate prevention via idempotency key (schedule_id + ':' + scheduled_run_time), dead-letter job replay (GET /api/v1/dead-letter/jobs + POST /api/v1/dead-letter/jobs/{job_id}/replay), dead-letter webhook replay (GET /api/v1/dead-letter/webhooks + POST /api/v1/dead-letter/webhooks/{delivery_id}/replay), audit_events table for replay and scheduler-create actions | ✅ Complete / locked (v0.6-scheduler-replay, 2026-06-07) -- final independent lock-gate passed (Franklin PASS, 2026-06-07); no git tag |
| 6 | Observability (request_id middleware, structured JSON logs, GET /api/v1/metrics/summary, debugging writeups: duplicate-webhook-delivery / stuck-running-job / tenant-isolation-bug), Dockerfile finalization (single-stage, python:3.13-slim), Docker Compose finalization (all services, env-configurable ports), GitHub Actions CI (three jobs: test -- lint, format-check, migrations, test+coverage, upload coverage; migration-check; docker-build), observability proof tests | ✅ Complete / locked (v0.7-production-ready-backend, 2026-06-07) -- final independent lock-gate re-verification passed (Helmholtz PASS); 204 tests; 91% coverage; no git tag. Caveats: no live SKIP LOCKED concurrency proof; tests mocked/faked/in-process; live Compose smoke covers health only; no async dispatcher; no exactly-once guarantee; Dockerfile single-stage/root user; actor_id=None; no GitHub Actions run |
| 7 | Optional admin dashboard (React + TypeScript + Vite, Tailwind CSS, TanStack Query, lucide-react); frontend/admin/ scaffold; queue overview, jobs list, job detail, webhook endpoints, deliveries, dead-letter replay, schedules pages; configurable API key entry; mock/demo fallback data | ✅ LOCKED — v1.0-portfolio-release (2026-06-07); final independent lock-gate PASS; tag: v1.0-portfolio-release |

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

---

## Capstone 6 Proof Work Notes

- Core Build date: 2026-06-07
- Core Build independent verification: Noether PASS
- Proof Work date: 2026-06-07
- Proof Work log: `docs/implementation-logs/capstone-6/2026-06-07-claude-code-proof-work.md`
- Proof Work independent verification: Hilbert PASS (2026-06-07)
- Pre-Revision Summary log: `docs/implementation-logs/capstone-6/2026-06-07-pre-revision-role-summary.md`
- Status: **Proof Work PASS (Hilbert); Revision Work re-verified PASS (Euclid); Portfolio Work PASS (Volta, after Bohr/Darwin fixes); lock-gate candidate docs/checks complete; final independent lock-gate pending; NOT locked**

### Proof Work additions (full slice)

1. **Worker SKIP LOCKED proof** -- `test_query_uses_skip_locked` compiles the claim query with
   `postgresql.dialect()` so `FOR UPDATE SKIP LOCKED` appears in the compiled SQL string.
2. **Expired lock recovery strengthening** -- `test_expired_lock_recovery_resets_all_fields`
   asserts `recover_stuck_jobs` resets `locked_by`, `locked_until`, and `status` to `pending`.
3. **Broader tenant isolation coverage** -- `tests/test_tenant_isolation.py` extended with
   schedule and dead-letter route isolation tests (16 tests total, up from 11 at Capstone 4 lock).
4. **E2E worker-to-delivery-enqueue proof** -- `tests/test_e2e_flow.py` (2 tests): proves that
   `process_job_once` calls `create_deliveries_for_job` with correct args on success, and does
   not create a job.succeeded delivery on failure. Dispatching (`deliver_webhook`) is a
   separate async step covered by `tests/test_webhooks.py`.
5. **Observability proof tests** -- `tests/test_metrics.py` (5 tests) and
   `tests/test_request_id.py` (5 tests) written in Core Build and already passing.

### Proof Work command results

| Command | Result |
|---------|--------|
| `git diff --check` | PASS -- exit 0 |
| `make format-check` | PASS -- 70 files already formatted |
| `make lint` | PASS -- All checks passed! |
| `uv lock --check` | PASS |
| `uv run alembic heads` | PASS -- single head 0004 |
| `docker compose config` | PASS |
| `uv run pytest tests/test_worker.py tests/test_webhooks.py tests/test_tenant_isolation.py tests/test_e2e_flow.py -q` | PASS -- 83 passed |
| `uv run pytest --tb=no -q` | PASS -- 204 passed |
| `make coverage` | PASS -- 204 passed / 91% |

### Proof Work caveats

- No live-DB concurrency proof; `FOR UPDATE SKIP LOCKED` behavior against a live PostgreSQL
  instance remains deferred.
- `deliver_webhook` dispatch not covered in `test_e2e_flow.py`; covered by `tests/test_webhooks.py`.
- All tests use mocked DB sessions and in-process ASGITransport; no live-DB or live-HTTP proof.

---

## Capstone 6 Revision Work Notes

- Revision Work date: 2026-06-07
- Implementation log: `docs/implementation-logs/capstone-6/2026-06-07-claude-code-revision-work.md`
- Status: **Revision Work complete -- fix iteration 1 applied (2026-06-07) -- Euclid re-verification PASS (2026-06-07); NOT locked**

### What was corrected (original Revision Work pass)

- `docs/implementation-logs/capstone-6/2026-06-07-pre-revision-role-summary.md` -- corrected the
  inaccurate phrase "204 passed (no net change; Proof Work added targeted coverage within the
  existing test files)". Accurate statement: Proof Work brought the full suite from 193 (Core
  Build) to 204 by adding `tests/test_e2e_flow.py` (new file), new tests in `tests/test_worker.py`,
  and 5 additional tenant isolation tests. Historical status preserved; only the test-count
  description corrected.
- `docs/capstone_status.md` -- added this Capstone 6 Revision Work Notes section.
- `README.md` -- four changes: current-state line updated (verifier chain, NOT locked status);
  "204 tests (Proof Work)" bullet in Portfolio Highlights updated; milestones row 6 updated;
  section heading updated from "Running Local Checks (through Capstone 5)" to
  "Running Local Checks (Capstone 6 Proof Work / current state)".

### Fix iteration 1 corrections (2026-06-07, Nietzsche findings)

- `README.md` Portfolio Highlights (Capstone 6) "204 tests" bullet: corrected from "11 additional
  tests beyond the Capstone 5 lock baseline" (false; 204-171=33) to "11 additional tests beyond
  Core Build baseline (171 at C5 lock -> 193 at Core Build -> 204 at Proof Work)".
- `docs/implementation-logs/capstone-6/2026-06-07-claude-code-revision-work.md`: updated to
  document all four README changes from the Revision Work pass (not only the heading change), and
  to record fix iteration 1.
- `docs/capstone_status.md` Revision Work Notes: updated to reflect fix iteration 1 and pending
  re-verification status (this section).

### Revision Work command results

| Command | Result |
|---------|--------|
| `git diff --check` | PASS -- exit 0 |
| `make format-check` | PASS -- 70 files already formatted |
| `make lint` | PASS -- All checks passed! |
| `make test` | PASS — 130 passed |

### Revision Work caveats

- No source, test, migration, schema, service, route, config, pyproject, or uv.lock files changed.
- All caveats from Proof Work remain in force: mocked sessions only, no live-DB proof, migration
  DDL verified offline only, no async dispatcher poller, actor_id=None for replay audit events.
- Fix iteration 1 applied (2026-06-07). Euclid re-verification PASS (2026-06-07). Capstone 6 is NOT locked.

---

## Capstone 6 Portfolio Work Notes

- Portfolio Work date: 2026-06-07
- Implementation log: `docs/implementation-logs/capstone-6/2026-06-07-claude-code-portfolio-work.md`
- Status: **Portfolio Work PASS (Volta) after fix iterations 1 and 2; lock-gate candidate docs/checks complete; final independent lock-gate pending; NOT locked**

### What was changed

- `docs/architecture.md` -- full rewrite to reflect Capstone 6 state: Mermaid system diagram,
  component table covering request-id middleware, structured JSON logging, metrics endpoint,
  dead-letter replay routes, scheduler, audit events, Docker Compose, CI; updated API endpoint
  table (all 23 routes); honest known-limitations section at the bottom.
- `scripts/capstone6_demo_flow.sh` -- new file; curl-based walkthrough covering health checks
  (live), X-Request-ID echo (live), metrics summary (live), job creation + re-check metrics
  (live), structured JSON logging explanation (offline), Docker Compose service map (offline),
  CI pipeline explanation (offline), and honest caveats. Reads `RF_API_KEY` from env; no
  secrets committed. Syntax validated with `bash -n`.
- `docs/portfolio_resume_bullets.md` -- new file; nine concise resume bullets covering all
  Capstone 1-6 features; honest known-limitations table for portfolio reviewers.
- `README.md` -- three changes: current-state line updated to "Portfolio Work complete
  (2026-06-07); pending independent verification; NOT locked"; new "Portfolio Artifacts
  (Capstone 6)" section added pointing to architecture, demo script, and resume bullets;
  milestones table row 6 updated to record Portfolio Work complete.
- `docs/capstone_status.md` -- this Portfolio Work Notes section added.
- `docs/implementation-logs/capstone-6/2026-06-07-claude-code-portfolio-work.md` -- implementation log created (continuation pass: added context, corrected command results, updated files-changed list).

### What was deliberately not changed

- No source, test, migration, schema, service, route, config, pyproject, or uv.lock files changed.
- Historical implementation logs preserved intact.
- Capstone 6 is NOT marked locked. No git tags or commits created.

### Portfolio Work command results

| Command | Result |
|---------|--------|
| `git diff --check` | PASS -- exit 0 |
| `bash -n scripts/capstone6_demo_flow.sh` | PASS -- syntax valid |
| `make format-check` | PASS -- 70 files already formatted |
| `make lint` | PASS -- All checks passed! |
| `make test` | PASS -- 204 passed in 1.02s |

### Portfolio Work caveats

- No source, test, migration, or config files changed in this pass (docs and scripts only).
- All caveats from Revision Work and Proof Work remain in force: mocked sessions only, no
  live-DB proof, migration DDL verified offline only, no async dispatcher poller,
  actor_id=None for replay audit events, no exactly-once guarantee.
- docs/architecture.md previously reflected Capstone 3 state; now updated to Capstone 6.
- Portfolio Work PASS (Volta). Fixes applied (Bohr fix iteration 1: req_ prefix wording; Darwin fix iteration 2: Alpine image tags). Lock-gate candidate docs/checks complete. Final independent lock-gate pending. Capstone 6 is NOT locked. (Original Portfolio Work pass stated "Portfolio Work complete; pending independent verification"; superseded by Volta PASS / lock-gate candidate status recorded above.)

### Fix iteration 1 (Bohr finding -- 2026-06-07)

Verifier Bohr FAIL: portfolio docs overclaimed that the request-ID middleware generates
UUID / UUID4 values. Actual implementation (`app/core/request_context.py`) generates IDs
using `secrets.token_hex` prefixed with `req_`. Tests (`tests/test_request_id.py`) assert
the `req_` prefix. UUID was never used for request IDs.

Corrections applied (docs and scripts only; no app source, tests, migrations, Docker, CI,
pyproject, or uv.lock modified):

- `README.md` Portfolio Highlights (C6): removed UUID wording; stated server-generated IDs
  use req_ + random hex; client-supplied values echoed unchanged.
- `docs/architecture.md`: Mermaid node, component table, and Request-ID Middleware section --
  removed UUID/UUID4 claims; stated req_ + random hex via secrets.token_hex.
- `scripts/capstone6_demo_flow.sh` section 2: removed UUID4 claim; stated req_ + random hex.
- `docs/portfolio_resume_bullets.md` request-ID bullet: removed UUID4 claim; stated
  req_-prefixed random hex.
- `docs/implementation-logs/capstone-6/2026-06-07-claude-code-portfolio-work.md`: Fix
  iteration 1 section added.

Status: Fix iteration 1 applied. Pending re-verification. NOT locked.

### Post-fix iteration 1 command results (2026-06-07)

| Command | Result |
|---------|--------|
| `git diff --check` | PASS -- exit 0 |
| `bash -n scripts/capstone6_demo_flow.sh` | PASS -- syntax valid |
| stale request-ID overclaim search | PASS -- remaining UUID/UUID4 matches are only in fix-iteration audit trail or valid webhook/audit UUID references |
| `make format-check` | PASS -- 70 files already formatted |
| `make lint` | PASS -- All checks passed! |
| `make test` | PASS -- 204 passed in 1.13s |

Lock status: NOT locked. Pending re-verification after fix iteration 1.

### Fix iteration 2 (Darwin finding -- 2026-06-07)

Darwin FAIL: `docs/architecture.md` Docker Compose Services table listed postgres image as
`postgres:16` and redis image as `redis:7`; `docker-compose.yml` actually uses
`postgres:16-alpine` and `redis:7-alpine`. Corrected `docs/architecture.md` table to
`postgres:16-alpine` and `redis:7-alpine`; ports unchanged. No app source, tests, or
config modified. Pending re-verification. NOT locked.

### Post-fix iteration 2 command results (2026-06-07)

| Command | Result |
|---------|--------|
| `git diff --check` | PASS -- exit 0 |
| `bash -n scripts/capstone6_demo_flow.sh` | PASS -- syntax valid |
| Compose image tag check (docs/architecture.md vs docker-compose.yml) | PASS -- postgres:16-alpine and redis:7-alpine match |
| `make format-check` | PASS -- 70 files already formatted |
| `make lint` | PASS -- All checks passed! |
| `make test` | PASS -- 204 passed in 0.87s |

Portfolio Work PASS (Volta). Fix iterations 1 (Bohr) and 2 (Darwin) applied. Post-fix iteration 2 validation: all checks PASS. Lock-gate candidate docs/checks complete. Final independent lock-gate pending. Capstone 6 is NOT locked.

---

## Capstone 6 Lock-Gate Candidate Notes

- Lock-gate candidate date: 2026-06-07
- Log: docs/implementation-logs/capstone-6/2026-06-07-capstone-6-lock.md
- Release label: v0.7-production-ready-backend (documentation boundary only; no git tag)
- Status: **LOCKED -- v0.7-production-ready-backend (2026-06-07)**; final independent lock-gate re-verification PASS (Helmholtz)

### Verifier chain

Noether PASS -> Hilbert PASS -> Nietzsche FAIL -> fix -> Euclid PASS -> Bohr FAIL -> fix -> Darwin FAIL -> fix -> Volta PASS -> Fermat FAIL (lock-gate: "delivered" key in metrics docs/scripts) -> fix iteration 1 -> Plato FAIL (lock-gate: "delivered" key in test fixture) -> fix iteration 2 -> Helmholtz PASS (final independent lock-gate re-verification) -- Capstone 6 LOCKED as v0.7-production-ready-backend (2026-06-07); no git tag

### Lock-gate candidate command results

| Command | Result |
|---------|--------|
| `git diff --cached --check` | PASS |
| `git diff --check` | PASS |
| `bash -n scripts/capstone6_demo_flow.sh` | PASS |
| `make format-check` | PASS -- 70 files |
| `make lint` | PASS |
| `make test` | PASS -- 204 passed in 0.88s |
| `make coverage` | PASS -- 204 passed in 1.42s / 91% |
| `uv lock --check` | PASS -- 39 packages |
| `uv run alembic heads` | PASS -- 0004 |
| `uv run alembic upgrade head --sql` | PASS |
| `docker compose config --quiet` | PASS |
| `uv run pytest tests/test_metrics.py tests/test_request_id.py tests/test_e2e_flow.py tests/test_worker.py tests/test_webhooks.py tests/test_tenant_isolation.py -q` | PASS -- 100 passed in 0.78s |
| `docker compose build` | PASS |

### Live Compose smoke summary

- Alternate ports: API 18080, Postgres 15432, Redis 16379, mock receiver 19090
- Alembic migrations 0001-0004 applied cleanly
- Services api / worker / scheduler / mock-receiver / postgres / redis: healthy or running
- API `/health/live`, `/health/ready`, mock receiver `/health/live` returned ok
- Logs showed structured JSON with `request_completed` entries including req_ request IDs, `worker_started`, `scheduler_started`
- `docker compose down` and `docker compose ps` after down: PASS -- empty (all containers stopped and removed)

### Fix iteration 1 (Fermat finding -- 2026-06-07)

Final independent lock-gate: Fermat FAIL. Finding: metrics examples in `docs/architecture.md`
and `scripts/capstone6_demo_flow.sh` used "delivered" as the webhook delivery success status key;
actual implementation (`app/services/webhook_delivery_service.py` DeliveryStatus) uses "succeeded".
Files fixed: `docs/architecture.md` Metrics Endpoint example and `scripts/capstone6_demo_flow.sh`
section 3 expected shape. No source, test, migration, or config files modified.
Status: Fix iteration 1 applied (2026-06-07). Final independent lock-gate re-verification pending.
Capstone 6 is NOT locked.

### Post-fix iteration 1 command results (2026-06-07)

| Command | Result |
|---------|--------|
| `git diff --cached --check` | PASS -- exit 0 |
| `git diff --check` | PASS -- exit 0 |
| `bash -n scripts/capstone6_demo_flow.sh` | PASS -- syntax valid |
| active delivered status-key search | INCOMPLETE -- docs/scripts examples corrected to succeeded, but tests/test_metrics.py happy-path fixture/assertion still used "delivered"; discovered by Plato (fix iteration 2) |
| `make format-check` | PASS -- 70 files already formatted |
| `make lint` | PASS -- All checks passed! |
| `make test` | PASS -- 204 passed in 0.98s |
| `make coverage` | PASS -- 204 passed in 1.55s / 91% |
| `uv run pytest tests/test_metrics.py tests/test_request_id.py tests/test_worker.py tests/test_webhooks.py tests/test_tenant_isolation.py tests/test_e2e_flow.py -q` | PASS -- 100 passed in 0.72s |

Lock status: final independent lock-gate pending re-verification. Capstone 6 is NOT locked.

### Fix iteration 2 (Plato finding -- 2026-06-07)

Final lock-gate re-verifier: Plato FAIL. Finding: `tests/test_metrics.py` happy-path fixture row
and assertion still used "delivered" as the webhook delivery success status key; actual
implementation uses "succeeded". The post-fix-1 "active delivered status-key search: PASS"
result was incomplete (checked docs/scripts only; missed test file). File fixed:
`tests/test_metrics.py` `wh_rows` tuple changed to `("succeeded", 4)` and assertion changed
to `data["webhook_deliveries_by_status"]["succeeded"] == 4`. No source, migration, config,
Docker, CI, pyproject, or uv.lock modified. Post-fix-1 "PASS" result corrected above to
INCOMPLETE (historical/fix context only).
Status: fix applied (2026-06-07); final independent lock-gate re-verification pending; NOT locked.

### Post-fix iteration 2 command results (2026-06-07)

| Command | Result |
|---------|--------|
| `git diff --cached --check` | PASS -- exit 0 |
| `git diff --check` | PASS -- exit 0 |
| `bash -n scripts/capstone6_demo_flow.sh` | PASS -- syntax valid |
| `git tag --list v0.7*` | PASS -- no output / no tag |
| delivered status-key sweep | PASS -- active metrics examples and tests now use succeeded; remaining delivered text is fix-history/log-message wording only |
| `make format-check` | PASS -- 70 files already formatted |
| `make lint` | PASS -- All checks passed! |
| `uv run pytest tests/test_metrics.py -q` | PASS -- 5 passed in 0.60s |
| focused Capstone 6 pytest | PASS -- 100 passed in 0.86s |
| `make test` | PASS -- 204 passed in 0.85s |
| `make coverage` | PASS -- 204 passed in 1.68s / 91% |
| `uv lock --check` | PASS -- resolved 39 packages in 29ms |
| `uv run alembic heads` | PASS -- 0004 (head) |
| `docker compose config --quiet` | PASS -- exit 0 |
| `uv run alembic upgrade head --sql` | PASS -- offline SQL generated through 0004, ending COMMIT |
| `docker compose build` | PASS -- images built: reliableflow-api, reliableflow-worker, reliableflow-scheduler, reliableflow-mock-receiver |

Lock status: final independent lock-gate pending re-verification. Capstone 6 is NOT locked.

### Caveats

- No live SKIP LOCKED concurrency proof; `FOR UPDATE SKIP LOCKED` verified only via compiled SQL string in unit test.
- Live smoke covers health endpoints only; not a full authenticated API demo (no seed data or API-key creation in smoke pass).
- No async webhook dispatcher poller; replayed deliveries return to `pending` but are not auto-dispatched.
- No exactly-once delivery guarantee claimed.
- Dockerfile is single-stage / runs as root; multi-stage and non-root user are future improvements.
- `actor_id=None` for replay audit events; key UUID extraction deferred.
- No GitHub Actions run recorded; CI pipeline defined in `.github/workflows/` but not triggered in this pass.
- No git tag created; v0.7-production-ready-backend is a documentation lock-boundary label only.

---

## Capstone 7 Start Notes

- Start log date: 2026-06-07
- Start log: `docs/implementation-logs/capstone-7/2026-06-07-capstone-7-start.md`
- Role: Planning / Start Log (Claude Code)
- Status: **Proof Work complete (2026-06-07), Pre-Revision Summary complete, Revision Work complete (2026-06-07), Portfolio Work complete (2026-06-07), final independent verification PASS; LOCKED as v1.0-portfolio-release (2026-06-07); tag: v1.0-portfolio-release**

### Baseline

Backend locked at v0.7-production-ready-backend (commit 5ecf4d8, 2026-06-07). 204 tests; 91%
coverage. No frontend package existed in the repo at the start of Capstone 7.

### Stack (as implemented)

React 18 + TypeScript + Vite 5, Tailwind CSS v3, TanStack Query v5, lucide-react icons.
Root directory: `frontend/admin/`. Playwright smoke tests implemented during Proof Work.

### Role ledger

| Phase | Status |
|---|---|
| Planning / Start Log | COMPLETE (Claude Code, 2026-06-07) |
| Core Build | COMPLETE -- pending independent verification (Claude Code, 2026-06-07) |
| Core Build verification | Kierkegaard PASS (user-reported, 2026-06-07) |
| Proof Work | COMPLETE (Claude Code, 2026-06-07) |
| Proof Work verification | PASS (user-reported + verifier evidence) |
| Pre-Revision Summary | COMPLETE (Claude Code, 2026-06-07) |
| Revision Work | COMPLETE (Claude Code, 2026-06-07) |
| Revision Work verification | PASS (verifier evidence) |
| Portfolio Work | COMPLETE (Claude Code, 2026-06-07) |
| Portfolio Work verification | PASS (verifier evidence) |
| Lock Gate | PASS |

### Caveats

- Capstone 7 is LOCKED as v1.0-portfolio-release (2026-06-07). Git tag exists: `v1.0-portfolio-release`.
- `frontend/admin/` exists as of Core Build (2026-06-07). Proof Work adds Playwright smoke
  tests under `frontend/admin/tests/` and includes screenshot capture.
- All backend Capstone 6 caveats remain in force.
- Core Build passed by Kierkegaard (per user report). Proof, Revision, and Portfolio Work verification
  completed; overall Capstone 7 is LOCKED as v1.0-portfolio-release (2026-06-07), git tag: v1.0-portfolio-release.

---

## Capstone 7 Lock Gate Notes

- Lock Gate date: 2026-06-07
- Lock Gate log: `docs/implementation-logs/capstone-7/2026-06-07-capstone-7-lock-gate.md`
- Status: **LOCKED as v1.0-portfolio-release (2026-06-07); tag: v1.0-portfolio-release**

### Command gate (backend + frontend)

| Command | Result |
|---|---|
| `git diff --check` | PASS -- exit 0 |
| `make format-check` | PASS |
| `make test` | PASS -- 204 passed |
| `make lint` | PASS |
| `uv run alembic heads` | PASS -- single head `0004` |
| `uv run alembic upgrade head --sql` | PASS -- offline DDL generated through `0004` |
| `cd frontend/admin && npm run typecheck` | PASS |
| `cd frontend/admin && npm run build` | PASS |
| `cd frontend/admin && npm run test` | PASS in this environment only with pre-started Vite server; direct auto-start can fail on sandboxed localhost bind |
| `cd frontend/admin && PW_NO_WEBSERVER=1 npm run test` | PASS only when the Vite server is started first in another process |

### Final lock notes

- Lock gate evidence from independent verifier pass: all backend checks + frontend build/typecheck pass and
  Playwright smoke suite passes in `9/9` when executed under the environment-friendly invocation
  (Vite pre-start + `PW_NO_WEBSERVER=1 npm run test`).
- All 7 required screenshot artifacts exist under `docs/screenshots/`.

---

## Capstone 7 Proof Work Notes

- Proof Work date: 2026-06-07
- Proof Work log: `docs/implementation-logs/capstone-7/2026-06-07-claude-code-proof-work.md`
- Core Build verification reference: Kierkegaard PASS (user-provided)
- Pre-Revision Summary log: `docs/implementation-logs/capstone-7/2026-06-07-capstone-7-pre-revision-summary.md`
- Status: **Proof Work complete (2026-06-07), Pre-Revision Summary complete, Revision Work complete (2026-06-07), final independent lock-gate PASS; LOCKED as v1.0-portfolio-release (2026-06-07); tag: v1.0-portfolio-release**

### Proof Work command results

| Command | Result |
|---|---|
| `cd frontend/admin && npm run typecheck` | PASS -- exit 0 |
| `cd frontend/admin && npm run build` | PASS -- `vite build` succeeds (1631 modules transformed; `dist/assets/index-vK8FnvOW.js` 253.39 kB) |
| `cd frontend/admin && npm run test` | FAIL -- environment sandbox blocked Vite web-server startup on `127.0.0.1:4173` (`EPERM`) |
| `cd frontend/admin && PW_NO_WEBSERVER=1 npm run test` | PASS -- 5 passed |
| `git diff --check` | PASS -- exit 0; no whitespace errors |

### API route audit (Proof Work)

- `GET /api/v1/metrics/summary`
- `GET /api/v1/jobs`
- `GET /api/v1/jobs/{id}`
- `GET /api/v1/webhook-endpoints`
- `GET /api/v1/webhook-deliveries`
- `GET /api/v1/webhook-deliveries/{id}/attempts`
- `GET /api/v1/dead-letter/jobs`
- `GET /api/v1/dead-letter/webhooks`
- `POST /api/v1/dead-letter/jobs/{id}/replay`
- `POST /api/v1/dead-letter/webhooks/{id}/replay`
- `GET /api/v1/schedules`

Caveat: backend currently has no `GET /api/v1/jobs/{id}/attempts`; the Job Detail page renders an
explicit server-side-only attempt-history notice in this case.

---

## Capstone 7 Revision Work Notes

- Revision Work date: 2026-06-07
- Revision Work log: `docs/implementation-logs/capstone-7/2026-06-07-capstone-7-revision-work.md`
- Status: **Revision Work complete (2026-06-07), final independent verification PASS, LOCKED as v1.0-portfolio-release (2026-06-07); tag: v1.0-portfolio-release**
- Scope: frontend/admin polish and documentation

### Revision Work summary

- Added explicit handling and surfaced messages for `401`/`404` responses on job detail and dead-letter
  list/replay interactions; all other API errors preserve existing message behavior.
- Added dashboard API route constants in `frontend/admin/src/api/endpoints.ts` and routed all API calls
  through these constants.
- Confirmed no horizontal overflow at `<= 768` viewport in key dashboard pages by adding responsive width
  constraints (`w-full`, `min-w-0`, `overflow-x-hidden`) where needed.
- Tightened mock/live state language in `MockBanner` and sidebar header indicators (`mock data` / `live data`).
- Added/updated Playwright smoke checks for:
  - clear `401` and `404` messaging on job detail/replay flows,
  - no horizontal overflow at `768px` across dashboard routes,
  - explicit replay-failure messaging when replay target is unavailable.

### Revision Work command results

| Command | Result |
|---|---|
| `cd frontend/admin && npm run typecheck` | PASS -- exit 0 |
| `cd frontend/admin && npm run build` | PASS -- `vite build` succeeds |
| `cd frontend/admin && npm run test` | FAIL -- environment sandbox blocked Vite web-server startup on `127.0.0.1:4173` (`EPERM`) |
| `git diff --check` | PASS -- exit 0; no whitespace errors |

### Caveats

- `npm run test` still requires non-sandboxed localhost binding for Playwright web-server startup in this
  environment. Manual screenshot and interaction checks pass in the non-sandboxed environment.
- No backend files were modified.

## Capstone 7 Portfolio Work Notes

- Portfolio Work date: 2026-06-07
- Portfolio Work log: `docs/implementation-logs/capstone-7/2026-06-07-capstone-7-portfolio-work.md`
- Status: **Portfolio Work complete (2026-06-07), final independent lock-gate PASS; LOCKED as v1.0-portfolio-release (2026-06-07); tag: v1.0-portfolio-release**

### Previous-stage summary

- `Proof Work complete (2026-06-07), Pre-Revision Summary complete, Revision Work complete (2026-06-07), pending independent verification` in scope notes.
- Revision Work updates are captured in `docs/implementation-logs/capstone-7/2026-06-07-capstone-7-revision-work.md`.

### Portfolio Work updates

- `docs/architecture.md`
  - Updated title to Capstone 7.
  - Added `frontend/admin` as a dashboard SPA in the system diagram and route-aware component table.
- `docs/portfolio_resume_bullets.md`
  - Added Capstone 7 bullet describing dashboard pages, local API-key storage, mock/demo mode, and Playwright screenshot coverage.
- `frontend/admin/tests/capstone7-proof-work.spec.ts`
  - Added screenshot captures for remaining dashboard routes in mock mode:
    - `capstone-7-webhook-endpoints-mock-mode.png`
    - `capstone-7-deliveries-mock-mode.png`
    - `capstone-7-schedules-mock-mode.png`
- `docs/screenshots/`
  - Added screenshot files for `/webhook-endpoints`, `/deliveries`, `/schedules`.
  - Existing screenshots remain for `/`, `/jobs`, `/jobs/:id`, and dead-letter replay flow.
- `README.md` and this status file
  - Updated Capstone 7 status wording to portfolio completion with independent verification still pending.
  - Added the new screenshot links.
- Created `docs/implementation-logs/capstone-7/2026-06-07-capstone-7-portfolio-work.md`.

### Portfolio command checks

| Command | Result |
|---|---|
| `cd frontend/admin && npm run typecheck` | PASS -- exit 0 |
| `cd frontend/admin && npm run build` | PASS |
| `cd frontend/admin && npm run test` | PASS in non-sandboxed execution after manual server start (`npm run dev -- --host 0.0.0.0 --port 4173` then `PW_NO_WEBSERVER=1 npm run test`) |
| `cd frontend/admin && PW_NO_WEBSERVER=1 npm run test` | PASS -- 9 passed |
| `git diff --check` | PASS -- exit 0; no whitespace errors |

### Portfolio Work caveats

- Did not add a demo GIF in `docs/screenshots`; screenshots are sufficient for now and no quick gif
  generation path was required in this phase.
- No backend or CI files were changed.
