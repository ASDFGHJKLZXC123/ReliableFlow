# Capstone 1 Pre-Revision Role Summary

**Date:** 2026-06-06  
**Purpose:** Snapshot of all completed Capstone 1 roles and verification outcomes before Revision Work begins.

---

## Role 1 — Pre-Build (Lead/Integrator)

**Log:** `2026-06-06-capstone-1-start.md`

Reviewed Capstone 0 locked state at commit `37eca38`. Defined full Capstone 1 target scope: four ORM models (`Workspace`, `ApiKey`, `Job`, `JobAttempt`), `JobStatus` enum, one Alembic migration, `X-Api-Key` auth dependency, three job endpoints (`POST /jobs`, `GET /jobs`, `GET /jobs/{job_id}`), Pydantic schemas, seed script, and test files for auth, jobs, and transitions.

No code written. No shell commands run.

**Outcome:** Pre-build complete. Scope boundary recorded.

---

## Role 2 — Core Build (Claude Code)

**Log:** `2026-06-06-claude-code-core-build.md`

Implemented all Capstone 1 files: models, schemas, `app/core/security.py`, `app/api/deps.py` (Bearer auth), `app/services/job_status.py`, `app/api/routes/jobs.py`, Alembic migration `0001_capstone1_core.py`, updated `app/main.py`, `scripts/seed.py`, `scripts/create_api_key.py`, `tests/test_auth.py`, `tests/test_jobs.py`.

Tests were not executed (no shell access in this role).

**Verifier: Copernicus — FAIL (6 must-fix defects)**

| # | Defect |
|---|--------|
| 1 | Duplicate `jobstatus` PostgreSQL enum creation in migration |
| 2 | Missing `greenlet` runtime dependency for SQLAlchemy async |
| 3 | Broken test fixtures using `AsyncSession.__new__` |
| 4 | Tests patched wrong dependency path (`routes.jobs.get_session` instead of `dependency_overrides`) |
| 5 | Ruff F821 forward reference errors in model files |
| 6 | Missing `?status=` filter on `GET /api/v1/jobs` |

---

## Role 3 — Revision 1 (Claude Code)

**Log:** `2026-06-06-claude-code-revision-1.md`

Fixed all six Copernicus must-fix items. Key changes:

- Migration: `create_type=False` on column enum definitions; single `create(checkfirst=True)` call controls type creation.
- `pyproject.toml`: added `greenlet` runtime dependency.
- Models: added `from __future__ import annotations` to resolve F821 in `job.py` and `workspace.py`.
- Tests: replaced `__new__` fixtures with `MagicMock`; switched to `dependency_overrides[get_session]`.
- Route: added `status: JobStatus | None = Query(default=None)` to `list_jobs`.
- Added `app/services/transitions.py` (`VALID_TRANSITIONS` dict + `is_valid_transition`) and `tests/test_transitions.py` (parametrized).
- Seed script made idempotent (skip if `demo` workspace exists).

No shell execution; correctness by code inspection only.

**Outcome:** Submitted for verification. No independent verifier log for this iteration; issues surfaced in Revision 2 and Verifier-Owned Revision instead.

---

## Role 4 — Revision 2 (Claude Code)

**Log:** `2026-06-06-claude-code-revision-2.md`

Sole file changed: `tests/test_jobs.py`.

- Replaced `__new__` fixtures with `types.SimpleNamespace` (compatible with Pydantic v2 `model_validate(from_attributes=True)`).
- Switched all session patches to `dependency_overrides[get_session]` with `finally` cleanup.
- `test_create_job_returns_201` temporarily monkey-patches `jobs_module.Job` to return a pre-built namespace.
- Removed stale `patch`, `Workspace`, and `Job` model imports.

**Outcome:** Submitted for verification.

---

## Role 5 — Revision 3 (Claude Code)

**Log:** `2026-06-06-claude-code-revision-3.md`

Added full `idempotency_key` support (which the pre-build spec required but Revisions 1–2 had not fully wired end-to-end):

- `app/models/job.py`: added `idempotency_key` column + partial unique index on `(workspace_id, idempotency_key) WHERE idempotency_key IS NOT NULL`.
- `app/schemas/job.py`: added `idempotency_key` to `JobCreate` (with length validators) and `JobRead`.
- `app/api/routes/jobs.py`: on create, if `idempotency_key` provided, queries for existing job; returns 200 + existing job on match, else inserts and returns 201.
- `alembic/versions/0001_capstone1_core.py`: added column + partial index; wired downgrade.
- `tests/test_jobs.py`: four new idempotency tests.

**Outcome:** Submitted for verification.

---

## Role 6 — Verifier-Owned Revision (Kepler → Tesla)

**Log:** `2026-06-06-verifier-owned-revision.md`

Verifier identified three blocking issues and fixed them directly:

1. **Auth contract drift** — `app/api/deps.py` was using `Authorization: Bearer` instead of `X-Api-Key`. Fixed to read `X-Api-Key` header; missing/invalid/revoked keys all return 401.
2. **Ruff F821 remaining** — `app/models/job.py` and `app/models/workspace.py` needed `TYPE_CHECKING` guards on relationship annotations. Fixed.
3. **Stale `uv.lock`** — refreshed after `greenlet` was added to `pyproject.toml`.
4. **Idempotency test harness** — `tests/test_jobs.py` create-path mock updated so `refresh()` populates response fields correctly.
5. **`tests/test_auth.py`** — updated all auth tests to use `X-Api-Key` header; missing-auth assertion corrected to 401.

**Commands run and results:**

| Command | Result |
|---------|--------|
| `uv run ruff check …` | PASS (after escalated rerun) |
| `uv lock` | PASS — 34 packages resolved |
| `make lint` | PASS |
| `uv lock --check` | PASS |
| `uv run pytest tests/test_jobs.py::test_create_job_with_idempotency_key_returns_201` | PASS (1 test) |
| `make test` | **PASS — 45 passed** |

**Verifier: Tesla — PASS**

---

## Role 7 — Proof Work (Claude Code, docs only)

**Log:** `2026-06-06-claude-code-proof-work.md`

Documentation-only pass. No source code modified. Files changed: `docs/api_examples.md`, `README.md`, and the proof log itself.

Documented the full vertical slice: auth flow, all three job endpoints, schema validators, state machine transitions, test counts (8 auth + 17 jobs + 16 transitions + 4 health = 45 total), and expected verification commands with their Tesla-confirmed results.

**Proof Work Fix Iteration 1 (James — FAIL on doc errors):**

- Corrected per-file test counts (auth 9→8, transitions 20→16).
- Clarified "no source code modified" scope.
- Attempted to fix misleading `curl | python3 -m json.tool` example (superseded).

**Proof Work Fix Iteration 2 (Epicurus — FAIL on curl example):**

- Split the POST create `curl` example into two separate commands: one for body (`-s … | json.tool`) and one for status code (`-s -o /dev/null -w "%{http_code}"`).

**Verifier: Dirac — PASS**

---

## Current State

| Area | Status |
|------|--------|
| Source code | Complete and lint-clean |
| Tests | 45 passing (`make test`) |
| Migration | Shape verified via `alembic upgrade head --sql` |
| Documentation | `docs/api_examples.md` and `README.md` updated |
| Lock file | Consistent (`uv lock --check` passes) |

**Ready to begin Revision Work.**

---

## Known Non-Blocking Concerns Carried Forward

1. **`canceled` vs `cancelled` spelling** — implementation uses `canceled` (one `l`) throughout; pre-build log used `cancelled` (two `l`s`). Code is internally consistent; no defect, noted for awareness.
2. **Duplicate transition helper module** — `app/services/job_status.py` (from Core Build) and `app/services/transitions.py` (added in Revision 1) both define transition logic. The route layer uses neither at present. One should be removed or consolidated during Revision Work.
3. **No live-DB integration test** — all 45 tests mock the database session. Real migration + constraint behavior (e.g., partial unique index, enum type) is unverified against a live PostgreSQL instance. Planned for Capstone 2.
4. **Idempotency race under concurrent duplicate requests** — the application-layer idempotency check in `create_job` is not atomic. Two concurrent identical requests could both pass the check and reach the DB unique constraint. Acceptable at Capstone 1 scope; concurrent safety is a Capstone 4 concern.
