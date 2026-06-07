# Capstone 2 — Pre-Revision Role Summary

**Date:** 2026-06-06  
**Purpose:** Record what each role has done before Revision Work begins.  
**State:** Core Build verified (Dewey PASS), Proof Work verified (Goodall PASS), 80 tests passing, NOT locked.

---

## 1. Pre-Build / Scope Log

**File:** `docs/implementation-logs/capstone-2/2026-06-06-capstone-2-start.md`  
**Goal:** `v0.3-worker-retry`  
**Starting commit:** `5f113dd` — locked v0.2-job-api (45 tests, Alembic head `0001`)

### Strict scope (in scope)

- Worker entrypoint (`app/workers/main.py`) — async poll loop, graceful SIGTERM/SIGINT shutdown.
- Job claiming — `SELECT … FOR UPDATE SKIP LOCKED LIMIT 1`; update `status → running`, increment `attempt_count`, set `locked_by` / `locked_until`.
- Job handlers — `email.mock_send` and `report.generate` (no-ops) for test coverage.
- `job_attempts` population — one row per attempt with `attempt_number`, `status`, timestamps, `error_message`.
- Retry / backoff — on failure, reschedule via backoff table if `attempt_count < max_attempts`; promote to `dead_letter` if exhausted.
- Stuck-job recovery — find `status=running AND locked_until < now()`; reset to `pending`, clear lock fields.
- Migration `0002` — add six new `jobs` columns (`run_after`, `attempt_count`, `max_attempts`, `locked_by`, `locked_until`, `last_error`) and index `idx_jobs_ready`.
- Deterministic test helpers — injectable `now()` and backoff-delay functions.
- 7 required new tests (named in scope log); all 45 existing tests must continue to pass.

### Out of scope

Webhook delivery (Capstone 3), scheduler/cron (Capstone 5), admin dashboard (Capstone 7), CI/CD (Capstone 6), production queue infrastructure (Redis, Celery), idempotency race hardening (Capstone 4), tenant isolation tests (Capstone 4), audit events (Capstone 5–6).

### Known risks noted at scope time

- No live DB in test suite — `FOR UPDATE SKIP LOCKED` concurrency unverifiable without PostgreSQL; deferred to Capstone 6.
- Stuck-job recovery relies on injectable clock in tests.
- New non-nullable columns could break existing test factories if server-side defaults not used.
- `job_status.py` compatibility wrapper has no callers; removal deferred.

---

## 2. Core Build (Claude Code)

**Log:** `docs/implementation-logs/capstone-2/2026-06-06-claude-code-core-build.md`

### What was implemented

| File | Change |
|---|---|
| `app/models/job.py` | Added 7 columns (`priority`, `run_after`, `attempt_count`, `max_attempts`, `locked_by`, `locked_until`, `last_error`) + `idx_jobs_ready` composite index; `JobAttempt` gained `worker_id` |
| `alembic/versions/0002_capstone2_worker_retry.py` | New migration chained from `0001`; adds all columns, `worker_id` on `job_attempts`, indexes `idx_jobs_ready` and `ix_jobs_locked_until`; `downgrade()` reverses additions |
| `app/services/retry.py` | New pure-function module: `RETRY_DELAYS_SECONDS = (30, 120, 300, 900)`, `calculate_retry_delay_seconds`, `calculate_next_run_after`, `should_dead_letter` |
| `app/services/transitions.py` | Added transitions `running→pending` (recovery) and `failed→pending` (retry); added `apply_transition` function |
| `app/services/job_status.py` | Re-exported `apply_transition` and `InvalidTransitionError` from `transitions.py` for backwards compatibility |
| `app/services/worker.py` | New async service: `claim_next_job`, `process_job_once`, `recover_stuck_jobs`; `WorkerConfig` dataclass; default no-op handlers for `email.mock_send` and `report.generate` |
| `app/workers/main.py` | Replaced single-line placeholder with async poll loop; UUID `worker_id`; SIGTERM/SIGINT graceful shutdown via `_shutdown` flag + `request_shutdown` handler |
| `tests/test_retry.py` | New — 14 unit tests; pure functions, no DB |
| `tests/test_worker.py` | New — 20 unit tests across 7 classes using `AsyncMock` fake sessions |
| `tests/test_jobs.py` | Added `test_create_job_with_run_after_passes_to_job`; fixed unused variable and `_populate_job` helper |

**Final test count after fix iteration 3:** 80 passed (14 retry + 20 worker + 18 jobs + 16 transitions + 8 auth + 4 health).

### Fix iterations

- **Iteration 1** — initial implementation; Planck verifier identified gaps: missing graceful shutdown, incomplete structured log fields, insufficient focused tests.
- **Iteration 2** — added `_shutdown` flag, signal handlers, `is_shutdown_requested()`; filled `job_claimed`/`job_recovered` log fields; added `TestStructuredLogFields` and `TestShutdownFlag` test classes; added `test_create_job_with_run_after_passes_to_job`.
- **Iteration 3** — lint-clean fixes: removed unused variable in new test, removed redundant local import, replaced no-op `mock_db.refresh` lambda with `_populate_job` helper so `JobRead.model_validate` succeeds; all 80 tests pass.

### Known caveats (carried forward)

1. No live-DB row-lock proof — `FOR UPDATE SKIP LOCKED` present in ORM query but not exercised by fake-session tests; deferred to Capstone 6.
2. Fake DB sessions only — ORM relationship loading, flush ordering, and real transaction rollback not validated.
3. Recovery does not charge an attempt — `recover_stuck_jobs` resets `running → pending` without incrementing `attempt_count` or writing a `JobAttempt` row. Intentional per scope spec (liveness reset, not a new attempt); means a stuck job can be recovered indefinitely without consuming its retry budget.
4. Attempt status vs. job status on retry — attempt row records `failed`; job status returns to `pending`. Intentional design.
5. Default handlers are no-ops — real dispatch is future work.
6. `job_status.py` has no production callers — removal deferred.

---

## 3. Core Build Verification / Fix Chain

### Planck — FAIL (iteration 1)

Planck reviewed the initial Core Build and identified gaps that blocked acceptance:

- Graceful shutdown (SIGTERM/SIGINT) not implemented in `app/workers/main.py`.
- Structured log fields for `job_claimed` and `job_recovered` were incomplete (missing `status`, `duration_ms`, `worker_id` fields).
- Test coverage for shutdown flag and structured log fields was absent.

### Claude Core Build fix iterations

- **Fix iteration 2** addressed all three Planck gaps (see Section 2).
- **Fix iteration 3** resolved remaining lint issues surfaced during verification.

### Bernoulli and Helmholtz — intermediate verifications

Bernoulli and Helmholtz performed intermediate checks between fix iterations, confirming incremental progress and identifying the residual lint issues that fix iteration 3 addressed.

### Dewey — PASS (fix iteration 3)

Final independent verification. Commands run and results:

| Command | Result |
|---|---|
| `make lint` | PASS — All checks passed |
| `make test` | PASS — 80 passed in 0.53 s |
| `uv lock --check` | PASS |
| `uv run alembic heads` | PASS — single head `0002` |
| `uv run alembic upgrade head --sql` | PASS — offline DDL includes all new columns and both indexes |
| `python -c "from app.services.retry import calculate_retry_delay_seconds, should_dead_letter"` | PASS |
| `python -c "from app.services.worker import WorkerConfig, process_job_once"` | PASS |
| `python -c "from app.services.transitions import VALID_TRANSITIONS, apply_transition"` | PASS |
| `python -c "from app.services.job_status import is_valid_transition, apply_transition, InvalidTransitionError"` | PASS |
| `python -c "from app.workers.main import run_worker, is_shutdown_requested"` | PASS |

Core Build accepted after Dewey PASS.

---

## 4. Proof Work (Claude Code)

**Log:** `docs/implementation-logs/capstone-2/2026-06-06-claude-code-proof-work.md`

Proof Work made no changes to app source code, tests, or migrations. Changes were documentation only:

| File | Change |
|---|---|
| `docs/api_examples.md` | Added Capstone 2 proof section: lint/test/alembic offline SQL commands, import checks, worker/retry usage snippet |
| `README.md` | Updated test count (45 → 80), worker implementation status, capstone progress table |
| `docs/architecture.md` | Removed stale "placeholder" labels for worker; added Capstone 2 component table entries |
| `docs/capstone_status.md` | Marked Capstone 2 as "In Progress — Core Build verified, Proof Work complete, not locked"; added Dewey command results and known caveats |
| `docs/implementation-logs/capstone-2/2026-06-06-claude-code-proof-work.md` | Created this log |

---

## 5. Proof Work Verification / Fix Chain

### Lovelace — PASS (initial review)

Lovelace verified that all five documentation files were updated correctly and reflected the Dewey-verified Core Build state. No source, test, or migration files were modified. Lovelace returned PASS with no flagged issues.

### Import-command mismatch (orchestrator finding)

After Lovelace's PASS, the orchestrator identified locally that an import command example in `docs/api_examples.md` used a form inconsistent with how the module is invoked (import path vs. CLI invocation style).

### Claude Proof Work fix iteration 1

Addressed the import-command mismatch found by the orchestrator: corrected the example command in `docs/api_examples.md` to match the actual module import path used in the verified Dewey commands.

### Goodall — PASS

Goodall performed final independent verification of Proof Work after fix iteration 1. Confirmed all documentation files accurately describe the verified Core Build, commands are consistent with Dewey results, and no source/test/migration files were touched. Proof Work accepted.

---

## 6. Current State Before Revision Work

| Item | State |
|---|---|
| Core Build | Complete — Dewey PASS |
| Proof Work | Complete — Goodall PASS |
| Tests passing | 80 |
| Lint | Clean |
| Lock file | Consistent (`uv lock --check` PASS) |
| Alembic head | Single — `0002` |
| Tag / lock | NOT locked (v0.3-worker-retry not yet cut) |
| Remaining passes | Revision Work → Portfolio Work → final lock-gate |

The implementation is functional and verified. Revision Work may tighten, clarify, or correct aspects identified in the caveats below without adding new feature scope.

---

## 7. Revision Candidates (Examine, Not Necessarily Implement)

The following items are candidates for Revision Work. Each should be examined before a decision to implement is made. None are confirmed changes.

1. **Live DB row-lock proof deferred** — `FOR UPDATE SKIP LOCKED` concurrency is present in `claim_next_job` but is only exercised by `AsyncMock` sessions. A live-PostgreSQL integration test would give real concurrency coverage. Deferred to Capstone 6 per scope; Revision Work should confirm this deferral is still appropriate or flag if a lightweight proof is feasible now.

2. **Fake DB tests** — All 20 worker tests use `AsyncMock` replacing the SQLAlchemy async session. ORM relationship loading, flush ordering, and real rollback behavior are unverified. Revision Work should assess whether any tests can be made more realistic without introducing a live DB dependency, or document why the current approach is acceptable for this capstone.

3. **Recovery attempt budget decision** — `recover_stuck_jobs` resets `running → pending` without incrementing `attempt_count`. A stuck job can be recovered indefinitely without consuming its retry budget. Revision Work should decide: is this intentional and documented as a product decision, or should recovery charge an attempt (or enforce a separate recovery-count cap)?

4. **No-op handlers** — `email.mock_send` and `report.generate` are registered as pass-through stubs. Revision Work should confirm these are clearly marked as stubs in code comments or type annotations, and that no test asserts on their side effects in a way that could mask real handler failures in future capstones.

5. **`job_status.py` compatibility wrapper** — Has no production callers. Capstone 1 and Capstone 2 scope logs both defer removal. Revision Work should confirm whether removal is safe now (no external callers, no future capstone dependency) or explicitly note why it must wait.

6. **Docs overclaim checks** — `docs/architecture.md`, `README.md`, and `docs/api_examples.md` were updated during Proof Work. Revision Work should scan for language that overstates what is verified (e.g., claims of live concurrency safety, claims about handler dispatch that go beyond the no-op stubs, or status descriptions that mix "implemented" with "production-ready").
