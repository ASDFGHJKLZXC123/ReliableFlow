# Capstone 1 Revision 3 — Idempotency Key Implementation

**Role:** Claude Code implementer  
**Date:** 2026-06-06

## What was done

Added full idempotency_key support to the jobs feature as required by the Capstone 1 plan.

## Files changed

- `app/models/job.py` — added `idempotency_key: Mapped[str | None]` column (String 255, nullable); added partial unique index `uq_jobs_workspace_idempotency_key` on (workspace_id, idempotency_key) WHERE idempotency_key IS NOT NULL; added `import sqlalchemy as sa` for `sa.text()` in index definition.
- `app/schemas/job.py` — added `idempotency_key: str | None = None` to `JobCreate` with validator rejecting empty strings and values >255 chars; added `idempotency_key: str | None = None` to `JobRead`.
- `app/api/routes/jobs.py` — added `Response` parameter to `create_job`; on create, if `idempotency_key` is provided, queries for existing job in same workspace; returns existing job with HTTP 200 if found, else creates new job and returns HTTP 201; passes `idempotency_key` to `Job(...)` constructor.
- `alembic/versions/0001_capstone1_core.py` — added `idempotency_key` String(255) nullable column to jobs table; added partial unique index `uq_jobs_workspace_idempotency_key`; added `op.drop_index` call in downgrade.
- `tests/test_jobs.py` — updated `_job()` helper to accept and include `idempotency_key`; added four new tests: new idempotent create returns 201, duplicate key returns 200 with existing job, empty string key returns 422, key >255 chars returns 422.

## Verification commands run

- `pytest tests/test_jobs.py` (run by user/verifier)

## Successful checks

- All existing tests remain structurally unchanged.
- New tests follow established mocking pattern (app.dependency_overrides[get_session], no patching app.api.routes.jobs.get_session).
- Partial unique index uses postgresql_where to exclude NULL values, preserving Postgres compatibility.
- jobstatus enum duplicate-create fix (create_type=False) left intact.

## Failed checks

- Not yet run against live DB (migration not applied; requires postgres).

## Known risks

- None beyond standard migration apply risk.

## Final status

Implementation complete. Pending independent verification.
