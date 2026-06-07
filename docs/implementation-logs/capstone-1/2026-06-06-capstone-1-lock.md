# Capstone 1 Lock — v0.2-job-api

**Date:** 2026-06-06  
**Status:** LOCKED  
**Deliverable:** v0.2-job-api

---

## What Was Done

Capstone 1 delivered the authentication and job API layer on top of the Capstone 0 foundation. This includes four ORM models, one Alembic migration, SHA-256 API-key auth, three job endpoints, a job state machine, idempotency support, functional seed and key scripts, and 45 passing tests.

This lock pass is documentation-only. No source code, test files, schemas, migrations, or configuration was modified. A git commit capturing all Capstone 1 work (source, tests, migration, and docs together) will be created immediately after this log is committed.

---

## Roles Completed

### Pre-Build (Lead/Integrator)
Reviewed Capstone 0 locked state at commit `37eca38`. Defined full Capstone 1 target scope. No code written.

**Outcome:** Scope boundary recorded.

---

### Core Build (Claude Code)
Implemented all Capstone 1 files: `app/models/` (Workspace, ApiKey, Job, JobAttempt), `app/schemas/job.py`, `app/core/security.py`, `app/api/deps.py`, `app/services/job_status.py`, `app/api/routes/jobs.py`, `alembic/versions/0001_capstone1_core.py`, updated `app/main.py`, `scripts/seed.py`, `scripts/create_api_key.py`, `tests/test_auth.py`, `tests/test_jobs.py`.

**Verifier: Copernicus — FAIL (6 must-fix defects)**

| # | Defect |
|---|--------|
| 1 | Duplicate `jobstatus` PostgreSQL enum creation in migration |
| 2 | Missing `greenlet` runtime dependency |
| 3 | Broken test fixtures using `AsyncSession.__new__` |
| 4 | Tests patched wrong dependency path |
| 5 | Ruff F821 forward reference errors in model files |
| 6 | Missing `?status=` filter on `GET /api/v1/jobs` |

---

### Revisions 1–3 (Claude Code)
Three sequential fix passes resolved all Copernicus defects and added the full `idempotency_key` feature end-to-end:

- Migration: `create_type=False` on column enum definitions; single `create(checkfirst=True)` controls type creation.
- `pyproject.toml`: added `greenlet` dependency.
- Models: `from __future__ import annotations` to resolve F821; `TYPE_CHECKING` guards on relationship annotations.
- Tests: replaced broken fixtures with `MagicMock` / `types.SimpleNamespace`; switched to `dependency_overrides[get_session]`.
- Route: `?status=` filter added; idempotency duplicate-check path added.
- Added `app/services/transitions.py` (`VALID_TRANSITIONS` + `is_valid_transition`) and `tests/test_transitions.py` (16 parametrized tests).
- Seed script made idempotent.
- Idempotency: `idempotency_key` column + partial unique index on `(workspace_id, idempotency_key)` in migration; application-layer check in route; four idempotency tests added.

No independent verifier log was issued between Revisions 1–3; issues surfaced in the Verifier-Owned Revision below.

---

### Verifier-Owned Revision (Kepler → Tesla)
Verifier identified and fixed three blocking issues:

1. **Auth contract drift** — `app/api/deps.py` was using `Authorization: Bearer` instead of `X-Api-Key`. Fixed to read `X-Api-Key`; missing/invalid/revoked keys return 401.
2. **Ruff F821 remaining** — `TYPE_CHECKING` guards added to `app/models/job.py` and `app/models/workspace.py`.
3. **Stale `uv.lock`** — refreshed after `greenlet` was added.
4. **Idempotency test harness** — `refresh()` mock updated so response fields populate correctly.
5. **`tests/test_auth.py`** — all auth tests updated to use `X-Api-Key`; missing-auth assertion corrected to 401.

**Verifier: Tesla — PASS**

| Command | Result |
|---------|--------|
| `make lint` | PASS |
| `uv lock` | PASS — 34 packages resolved |
| `uv lock --check` | PASS |
| `make test` | **PASS — 45 passed** |

---

### Proof Work (Claude Code — docs only)
Documentation-only pass. No source code modified. Files changed: `docs/api_examples.md`, `README.md`, and the proof log.

Documented the full vertical slice: auth flow, all three job endpoints, schema validators, state machine transitions, test breakdown (8 auth + 17 jobs + 16 transitions + 4 health = 45 total), and curl examples.

Two fix iterations required (doc count corrections and curl example split).

**Verifier: Dirac — PASS**

---

### Revision Work (Claude Code — docs only)
Reviewed and corrected all Capstone 1 documentation for accuracy and consistency.

**Verifier: Hume — PASS**

---

### Portfolio Work (Claude Code — docs only)
Updated `README.md`, `incomplete.md`, `docs/capstone_status.md`, and `docs/architecture.md` to accurately reflect the post-revision state.

One fix iteration required (function name `get_current_workspace` → `require_workspace` in `docs/architecture.md`; schema name `JobList` → `JobListRead` in `incomplete.md`; heading corrected in `docs/capstone_status.md`).

**Verifier: Russell — PASS**

---

### Final Lock-Gate (Kant — PASS)

| Command | Result |
|---------|--------|
| `make lint` | PASS |
| `make test` | **PASS — 45 passed** |
| `uv lock --check` | PASS |
| `uv run alembic heads` | PASS — `0001` is head |
| `uv run alembic upgrade head --sql` | PASS — DDL printed for all four tables |
| `python -c "from app.services.job_status import is_valid_transition; from app.services.transitions import VALID_TRANSITIONS"` | PASS |

No must-fix-now blockers remain.

---

## Files Changed or Inspected

All source files were inspected; **no source files were modified** during this lock pass.

Log file created:
- `docs/implementation-logs/capstone-1/2026-06-06-capstone-1-lock.md`

---

## Known Caveats

| Caveat | Detail |
|--------|--------|
| No live-DB integration test | All 45 tests mock the database session. Migration DDL verified via `alembic upgrade head --sql` only. Constraint behavior (partial unique index, PostgreSQL enum type) unconfirmed against a live database. Planned for Capstone 2. |
| Idempotency race condition | Application-layer duplicate check on `create_job` is not atomic. Concurrent identical requests can both pass the check before the DB unique constraint fires. Hardening deferred to Capstone 4. |
| `job_status.py` compatibility wrapper | `app/services/job_status.py` re-exports from `transitions.py` but has no callers at Capstone 1 scope. Safe to remove in a later capstone. |
| `test_create_job_returns_201` monkeypatch | One test in `tests/test_jobs.py` monkey-patches `jobs_module.Job` directly. Minor test-quality note; does not affect correctness of the test suite. |
| `canceled` spelling | Implementation uses `canceled` (one `l`) throughout. Pre-build log used `cancelled` (two `l`s`). Code is internally consistent; no defect. |

---

## Known Risks

- Worker and scheduler remain placeholders; `incomplete.md` documents this clearly.
- `mock_receiver` has no HMAC verification; acceptable at Capstone 1 scope.
- All routes are scoped behind `X-Api-Key` auth; no public job submission without a valid key.

---

## Final Status

**v0.2-job-api: LOCKED**

All Capstone 1 scope is complete. All five verifier checkpoints passed (Tesla, Dirac, Hume, Russell, Kant). No source edits made in this lock pass. Git commit will be created immediately after this log is committed.
