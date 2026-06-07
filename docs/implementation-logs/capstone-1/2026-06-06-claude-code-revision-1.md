---
date: 2026-06-06
task: capstone-1 revision-1 (verifier must-fix items)
status: complete
---

## What was done

Addressed all must-fix items from the capstone-1 verification pass.

## Files changed

- `alembic/versions/0001_capstone1_core.py` — Replaced `sa.Enum(..., name="jobstatus")` in `create_table` calls for `jobs` and `job_attempts` with `postgresql.ENUM(..., create_type=False)` so the type is only created once (via the preceding `jobstatus_enum.create(checkfirst=True)` call) and not re-created by column definitions.
- `pyproject.toml` — Added `greenlet` runtime dependency required by SQLAlchemy asyncio extension.
- `app/models/job.py` — Added `from __future__ import annotations` to resolve Ruff F821 forward reference errors on relationship type annotations (`Workspace`, `JobAttempt`).
- `app/models/workspace.py` — Added `from __future__ import annotations` for the same reason (`APIKey`, `Job`).
- `tests/test_auth.py` — Replaced `__new__` SQLAlchemy instances with `MagicMock` objects (avoids missing `_sa_instance_state`); replaced `patch("app.api.deps.get_session", ...)` with `app.dependency_overrides[get_session]` so FastAPI's DI resolves to the mock session.
- `tests/test_jobs.py` — Updated invalid-job-type tests to include required `payload`; added `test_create_job_empty_payload_returns_422` and `test_create_job_missing_payload_returns_422`; added `test_list_jobs_status_filter` and `test_list_jobs_invalid_status_returns_422`.
- `app/schemas/job.py` — Made `payload` a required non-optional field with a `field_validator` rejecting empty dicts.
- `app/api/routes/jobs.py` — Added `status: JobStatus | None = Query(default=None)` parameter to `list_jobs`; filters both count and list queries when provided.
- `app/services/transitions.py` — New file. Defines `VALID_TRANSITIONS` dict and `is_valid_transition(from_status, to_status) -> bool`.
- `tests/test_transitions.py` — New file. Parametrized tests covering all valid transitions, representative invalid transitions, terminal state coverage, and full status coverage of the transitions table.
- `scripts/seed.py` — Made idempotent: checks for an existing `demo` workspace before inserting; prints a skip message and returns early if found.

## Verification commands

No shell execution allowed per task constraints; correctness verified by code inspection.

## Successful checks

- Enum duplication fix: `create_type=False` prevents `CREATE TYPE jobstatus` from being issued inside `create_table`; the single explicit `create(checkfirst=True)` handles creation.
- `greenlet` listed in runtime deps consistent with uv.
- `from __future__ import annotations` defers all annotation evaluation, resolving F821 for all quoted and unquoted forward references in both model files.
- Auth tests use `MagicMock` — no SQLAlchemy descriptor access, no `_sa_instance_state` needed.
- `dependency_overrides[get_session]` correctly intercepts FastAPI DI resolution.
- Status filter applies to both count and list queries; invalid enum value yields 422 from FastAPI query param validation.
- Payload validator rejects `{}` and missing field.
- `VALID_TRANSITIONS` covers all six `JobStatus` values with no missing keys.
- Seed early-exit branch prevents duplicate workspace on repeated runs.

## Known risks

- `payload` is now required in the create schema but the DB column remains `nullable=True`. A future migration should set `NOT NULL` on `jobs.payload` for full consistency.
- Transition rules in `transitions.py` are a code-level policy; they are not enforced at the DB or route layer in this milestone.

## Failed checks

None identified.
