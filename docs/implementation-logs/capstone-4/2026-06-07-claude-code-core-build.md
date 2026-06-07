# Capstone 4 -- Core Build Implementation Log

- **Date:** 2026-06-07
- **Role:** Claude Code / Core Build implementer
- **Release label:** v0.5-saas-hardening (Core Build only -- NOT locked)

---

## What Was Done

Implemented all three Capstone 4 Core Build deliverables as scoped in
`docs/implementation-logs/capstone-4/2026-06-07-capstone-4-start.md`.

### 1. Atomic Idempotency Hardening (`app/api/routes/jobs.py`)

**Problem:** The existing create-job handler used a read-then-write (check-then-insert) pattern.
Under concurrent duplicate requests, both requests could pass the `SELECT` check before either
committed, causing a unique constraint violation on the partial index
`(workspace_id, idempotency_key)`. This would surface as an unhandled `IntegrityError` (500)
rather than the correct 200 response.

**Solution:** Wrapped `await db.commit()` in a `try/except IntegrityError` block. On conflict:
- Rollback the failed transaction.
- Re-fetch the existing row (which the other request committed).
- Return 200 with the existing job.

The application-layer pre-check (`SELECT` before `INSERT`) is retained for the common case
(no race) to avoid the overhead of always relying on exception handling for flow control.
Non-idempotent creates (no `idempotency_key`) re-raise `IntegrityError` immediately so other
constraint violations are not swallowed.

**Caveat:** The `IntegrityError` recovery path is tested with mocked DB sessions only. True
live-DB concurrency proof (two real connections racing) is deferred to Capstone 6 per the
pre-build scope contract.

### 2. Tenant Isolation Tests (`tests/test_tenant_isolation.py`)

New file with 11 tests across all three route groups:

**Job routes (5 tests):**
- `test_list_jobs_query_filters_by_workspace_id` -- asserts `workspace_id` in all execute calls
- `test_list_jobs_does_not_return_other_workspace_jobs` -- empty result when ws_b jobs filtered
- `test_get_job_wrong_workspace_returns_404` -- 404 when job belongs to ws_b, authed as ws_a
- `test_get_job_query_filters_by_workspace_id` -- asserts `workspace_id` in get-by-id query
- `test_create_job_uses_authenticated_workspace_id` -- created job carries ws_a.id, not caller-supplied

**Webhook endpoint routes (4 tests):**
- `test_list_endpoints_query_filters_by_workspace_id`
- `test_get_endpoint_wrong_workspace_returns_404`
- `test_patch_endpoint_wrong_workspace_returns_404`
- `test_delete_endpoint_wrong_workspace_returns_404`

**Webhook delivery routes (2 tests):**
- `test_list_deliveries_query_filters_by_workspace_id`
- `test_get_delivery_wrong_workspace_returns_404`

All tests assert `workspace_id` is present in the SQLAlchemy statement string where applicable
and that cross-workspace access returns 404 or empty results. These are mocked query-shape and
route-behavior tests; they do not prove live DB data isolation (deferred to Capstone 6).

### 3. New Idempotency Tests in `tests/test_jobs.py` (2 tests)

- `test_idempotency_atomic_conflict_returns_200` -- exercises the `IntegrityError` recovery path
  directly: mock `db.commit` raises `SAIntegrityError`, second `db.execute` returns the existing
  row; asserts response is 200 with the existing job's id and that `db.rollback` was called once.
- `test_concurrent_idempotency_simulation_no_500` -- uses `asyncio.gather` with a session factory
  that hands out two different mock sessions per call (one normal, one conflict). Both requests must
  return 2xx; neither may return 500.

### 4. API Key Auth Docs (`docs/api_key_auth.md`)

New file documenting:
- Header name (`X-Api-Key`), key format (`rfk_<64 hex chars>`), example
- SHA-256 hashed storage; raw key shown once
- Revocation via `APIKey.is_revoked = True` (`api_keys.is_revoked = true`)
- 401 cases (missing, wrong, revoked)
- Rationale for keeping `X-Api-Key` instead of switching to `Authorization: Bearer`
- Note that Bearer alias is not implemented in Capstone 4

### 5. Docs Updates

- `docs/capstone_status.md` -- Capstone 4 row updated to "Core Build complete, NOT locked";
  Core Build section added with deliverables, test count, command results, and caveats.
- `README.md` -- current-state line updated to "Core Build complete, NOT locked"; test count
  updated from 117 to 130.

---

## Files Changed

| File | Action |
|------|--------|
| `app/api/routes/jobs.py` | Modified -- `IntegrityError` import + recovery block in `create_job` |
| `tests/test_jobs.py` | Modified -- 2 new idempotency tests |
| `tests/test_tenant_isolation.py` | Created -- 11 tenant isolation tests |
| `docs/api_key_auth.md` | Created -- API key auth documentation |
| `docs/capstone_status.md` | Modified -- Capstone 4 row + Core Build section |
| `README.md` | Modified -- current-state line + test count |
| `docs/implementation-logs/capstone-4/2026-06-07-claude-code-core-build.md` | Created -- this file |

---

## Verification Commands Run

| Command | Result |
|---------|--------|
| `git diff --cached --check` | PASS -- exit 0 |
| `git diff --check` | PASS -- exit 0 |
| `make lint` | PASS -- `All checks passed!` |
| `make test` | PASS -- 130 passed (0 failed) |
| `uv lock --check` | PASS -- lock file consistent |
| `uv run alembic heads` | PASS -- single head `0003` |
| `uv run alembic upgrade head --sql` | PASS -- offline DDL printed (run during fix iteration 1) |

---

## Successful Checks

- All 117 baseline tests continue to pass; no regressions.
- 13 new tests added (2 idempotency + 11 tenant isolation), all passing.
- `make lint` (ruff) passes with no warnings on all changed files.
- `uv lock --check` -- no dependency changes needed.
- `alembic heads` -- single head `0003`; no new migration required (partial unique index
  on `(workspace_id, idempotency_key)` was already created in migration `0001`).

---

## Failed Checks

None.

---

## Suspected Causes for Failures

N/A.

---

## Known Risks and Caveats

- **No live-DB concurrency proof.** The `IntegrityError` recovery path is exercised via
  `SAIntegrityError` raised from a mock. A real race between two PostgreSQL connections is not
  tested. Deferred to Capstone 6.
- **asyncio.gather simulation.** The concurrent test uses a session factory iterator to hand
  different sessions to each of the two gathered requests. This is a mocked simulation, not a
  true parallel HTTP load test. The asyncio event loop is single-threaded; requests interleave
  at await points rather than running on separate OS threads.
- **Tenant isolation tests use query string inspection.** Assertions like
  `"workspace_id" in str(stmt).lower()` rely on SQLAlchemy's string representation including the
  column name in the WHERE clause. This is stable for the current ORM usage but could break if
  the query is restructured to use positional bind parameters without the column name visible.
- **No new migration.** The partial unique index was created in `0001`. If that migration is
  examined in Capstone 6 live-DB tests, the index behavior must be verified there.
- **`app/services/job_status.py` re-export** is still present with no callers. Flagged at
  Capstone 1; safe to remove in Revision Work if no callers found at that time.

---

## Final Status

**Capstone 4 Core Build COMPLETE. 130 tests pass. NOT locked.**
Proof Work, Revision Work, Portfolio Work, and final independent lock-gate remain outstanding.

---

## Fix Iteration 1 -- 2026-06-07 (Gauss FAIL findings)

### Gauss FAIL Summary

Gauss ran all command gates (PASS) but returned FAIL on four accuracy/wording issues:

1. Auth docs used `is_active = false` / `APIKey.is_active`; actual model uses `is_revoked`.
2. README.md and capstone_status.md described "atomic ON CONFLICT"; code uses `IntegrityError` recovery.
3. `uv run alembic upgrade head --sql` was missing from Core Build command tables.
4. `tests/test_tenant_isolation.py` top docstring overclaimed live two-workspace proof; delete endpoint test lacked `workspace_id` query assertion.

### Changes Made

| File | Change |
|------|--------|
| `docs/api_key_auth.md` | Changed `is_active = false` -> `is_revoked = true`; `is_active = false` -> `is_revoked = true` |
| `README.md` | Changed "atomic ON CONFLICT" -> "IntegrityError recovery against existing partial unique index" |
| `docs/capstone_status.md` | Same ON CONFLICT -> IntegrityError fix in capstone row; added `uv run alembic upgrade head --sql` PASS row to Core Build command table |
| `docs/implementation-logs/capstone-4/2026-06-07-claude-code-core-build.md` | Fixed revocation wording; added `uv run alembic upgrade head --sql` PASS row; narrowed tenant isolation description to mocked query-shape/route-behavior |
| `tests/test_tenant_isolation.py` | Narrowed top docstring; added `workspace_id` query assertion to `test_delete_endpoint_wrong_workspace_returns_404` |

### Fix Iteration 1 Command Results

| Command | Result |
|---------|--------|
| `git diff --cached --check` | PASS -- exit 0 |
| `git diff --check` | PASS -- exit 0 |
| `make lint` | PASS -- `All checks passed!` |
| `make test` | PASS -- 130 passed |
| `uv lock --check` | PASS |
| `uv run alembic heads` | PASS -- single head `0003` |
| `uv run alembic upgrade head --sql` | PASS -- offline DDL printed for all tables through `0003` |
| `uv run pytest tests/test_jobs.py tests/test_tenant_isolation.py` | PASS |

### Fix Iteration 1 Status

All Gauss FAIL findings resolved. 130 tests pass. Docs and test docstring now match implementation.

---

## Fix Iteration 2 -- 2026-06-07 (Sagan FAIL finding)

### Sagan FAIL Summary

Sagan returned FAIL on one stale-wording finding:

1. `docs/capstone_status.md` **Scoped deliverables** item 1 (around line 252) still described
   the Capstone 4 deliverable as replacing read-then-write with `INSERT ... ON CONFLICT`. This
   conflicted with the actual Core Build implementation, which hardens read-then-write with
   `IntegrityError` recovery against the existing partial unique index.

### Change Made

| File | Change |
|------|--------|
| `docs/capstone_status.md` | Rewrote Scoped deliverables item 1: replaced `INSERT ... ON CONFLICT` description with `IntegrityError` recovery wording (rollback + tenant-scoped re-fetch -> 200); added parenthetical noting `ON CONFLICT` was a Pre-Build candidate option, not what Core Build implemented. |

No source or test changes. No other `ON CONFLICT` current-state claims found in README.md,
`docs/api_key_auth.md`, or `docs/implementation-logs/capstone-4/2026-06-07-claude-code-core-build.md`
(remaining mentions are historical fix-iteration records or clearly-marked Pre-Build planning notes).

### Fix Iteration 2 Command Results

| Command | Result |
|---------|--------|
| `git diff --cached --check` | PASS -- exit 0 |
| `git diff --check` | PASS -- exit 0 |
| `make lint` | PASS |
| `make test` | PASS -- 130 passed |
| `uv lock --check` | PASS |
| `uv run alembic heads` | PASS -- single head `0003` |
| `uv run alembic upgrade head --sql` | PASS |
| `uv run pytest tests/test_jobs.py tests/test_tenant_isolation.py` | PASS |

### Fix Iteration 2 Status

Sagan FAIL finding resolved. Docs wording now consistently reflects the `IntegrityError` recovery
implementation. 130 tests pass. NOT locked.
