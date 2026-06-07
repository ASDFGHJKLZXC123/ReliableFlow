# Capstone 2 Lock Log

**Status: LOCKED — v0.3-worker-retry**
**Lock date: 2026-06-06**
**Final lock-gate verifier: Halley — PASS**

---

## Roles Completed

| Role | Verifier(s) | Outcome | Notes |
|------|-------------|---------|-------|
| Pre-Build | (none) | Scope log only | Scope log written by implementer; no independent verifier assigned |
| Core Build | Planck → Bernoulli → Helmholtz → Dewey | PASS (after iterations) | Planck FAIL on iteration 1; Bernoulli and Helmholtz intermediate failures/checks; Dewey final PASS |
| Proof Work | Lovelace → Goodall | PASS (after fix) | Lovelace PASS on docs; orchestrator found job_status import mismatch locally; Claude fix iteration 1; Goodall PASS |
| Pre-Revision Summary | Mendel → Cicero | PASS (after fix) | Mendel FAIL on summary issues; Claude fix iteration 1; Cicero PASS |
| Revision Work | Aquinas → Leibniz | PASS (after fix) | Aquinas FAIL on stale status/non-ASCII comments; Claude fix iteration 1; Leibniz PASS |
| Portfolio Work | Lagrange → Parfit → Rawls → Halley | PASS (after iterations) | Lagrange FAIL; Claude fix iteration 1; Parfit PASS; Rawls final lock-gate doc review FAIL on integration-test wording; Claude doc fix; Halley final lock-gate PASS |

---

## Verifier Chain Summary

| Verifier | Role | Outcome | Notes |
|----------|------|---------|-------|
| (none) | Pre-Build | — | Scope log only; no independent verifier |
| Planck | Core Build (iteration 1) | FAIL | Gaps identified; implementation iterated |
| Bernoulli | Core Build (iteration 2) | Partial | Further corrections incorporated |
| Helmholtz | Core Build (iteration 3) | Partial | Additional corrections incorporated |
| Dewey | Core Build final verification | PASS | 80 tests pass; all import checks clean |
| Lovelace | Proof Work | PASS | Docs reviewed; did not independently re-run retry math |
| Goodall | Proof Work (post-fix) | PASS | Worker lifecycle and recovery logic reviewed |
| Mendel | Pre-Revision Summary | FAIL | Summary issues identified; Claude fix iteration 1 applied |
| Cicero | Pre-Revision Summary (post-fix) | PASS | Caveats and open items catalogued accurately |
| Aquinas | Revision Work | FAIL | Stale status and non-ASCII comments flagged; Claude fix iteration 1 applied |
| Leibniz | Revision Work (post-fix) | PASS | Offline migration SQL and AsyncMock baseline accepted |
| Lagrange | Portfolio Work | FAIL | Portfolio narrative issues identified; Claude fix iteration 1 applied |
| Parfit | Portfolio Work (post-fix) | PASS | Caveat language confirmed honest and complete |
| Rawls | Portfolio Work (lock-gate doc review) | FAIL | Integration-test wording flagged; Claude doc fix applied |
| Halley | Final lock-gate | PASS | All gate commands clean; lock approved |

---

## Final Lock-Gate Commands and Results (Halley)

| Command | Result |
|---------|--------|
| `make lint` | PASS |
| `make test` | PASS — 80 passed, 0 failed |
| `uv lock --check` | PASS |
| `uv run alembic heads` | PASS — single head `0002` |
| `uv run alembic upgrade head --sql` | PASS — offline DDL printed for all Capstone 2 columns and indexes |
| import check: `app.services.retry` | PASS |
| import check: `app.services.worker` | PASS |
| import check: `app.services.transitions` | PASS |
| import check: `app.services.job_status` | PASS |
| import check: `app.workers.main` | PASS |

---

## Files Changed in Capstone 2

**New files:**

- `app/services/retry.py` — pure retry/backoff functions (`calculate_retry_delay_seconds`, `calculate_next_run_after`, `should_dead_letter`)
- `app/services/worker.py` — `claim_next_job`, `process_job_once`, `recover_stuck_jobs`, `WorkerConfig`
- `app/workers/main.py` — async poll loop with SIGTERM/SIGINT graceful shutdown
- `alembic/versions/0002_capstone2_worker_retry.py` — migration chained from `0001`
- `tests/test_retry.py` — 14 retry unit tests
- `tests/test_worker.py` — 20 worker state-machine tests

**Modified files:**

- `app/services/transitions.py` — added `running→pending`, `failed→pending`, `apply_transition`
- `app/services/job_status.py` — re-exported new symbols from transitions
- `app/models/job.py` — 7 new columns (`priority`, `run_after`, `attempt_count`, `max_attempts`, `locked_by`, `locked_until`, `last_error`) + `idx_jobs_ready` index
- `app/schemas/job.py` — schema updates for new fields
- `app/api/routes/jobs.py` — route updates consistent with new model fields
- `tests/test_jobs.py` — updated to reflect new model and schema fields
- `docs/api_examples.md` — updated examples
- `docs/architecture.md` — worker and retry architecture documented
- `docs/capstone_status.md` — progress tracking
- `README.md` — current state and milestones updated

---

## Known Caveats (Non-Blocking)

- **No live DB row-lock proof.** All 35 new worker/retry tests use `AsyncMock` sessions. `SELECT … FOR UPDATE SKIP LOCKED` concurrency behavior under concurrent workers is untested against a real PostgreSQL instance. Deferred to Capstone 6.
- **AsyncMock worker tests only.** Worker state-machine correctness is verified through mocked async sessions. Live integration tests are a Capstone 6 item.
- **Offline migration SQL only.** Migration DDL was verified via `alembic upgrade head --sql` (no live DB). Constraint and index behavior against a running PostgreSQL instance is not confirmed until a live-DB test environment exists.
- **No-op job handlers.** Default handlers for `email.mock_send` and `report.generate` are no-ops. Real handler dispatch is future work (Capstone 5+).
- **Recovery does not charge attempt budget.** `recover_stuck_jobs` resets `running` jobs back to `pending` without incrementing `attempt_count`. This is intentional per Capstone 2 scope specification.
- **Capstone 3+ deferrals.** Webhook delivery (Capstone 3), idempotency hardening (Capstone 4), observability (Capstone 5), and Docker/CI finalization (Capstone 6) are not implemented.

---

## Lock Docs Fix — Iteration 1 (2026-06-06)

Erdos reviewed this lock log and identified the following issues:

- Pre-Build was falsely attributed to Planck as a verified PASS. It was a scope log only; no independent verifier was assigned.
- The Roles Completed table and Verifier Chain Summary did not accurately record the full iteration history (FAILs before final PASSes, Mendel's pre-revision summary failure, Aquinas's revision failure, Lagrange's portfolio failure, Rawls's lock-gate doc review failure).
- The Verifier Chain Summary overstated Lovelace's scope (did not independently verify retry math) and Aquinas's scope (did not independently confirm no-op/recovery decisions).

Fixes applied in this iteration: Roles Completed table rewritten to truthfully record the iteration path. Verifier Chain Summary rewritten with accurate FAIL/PASS outcomes per verifier. No source code, tests, migrations, or non-log docs were modified.

No commands were rerun as part of this doc-only fix. Erdos's findings were documentation-level only. Halley's final lock-gate results (all PASS, 80 tests) remain the authoritative gate record and are unchanged.

---

## Git Commit

A git commit tagging this lock (`v0.3-worker-retry`) will be created after this lock log is accepted by the Lead/Integrator.
