# Capstone 1 — Revision 2 Implementation Log

**Date:** 2026-06-06  
**Role:** Claude Code Implementer

## What was done

Fixed verifier-blocking issues in `tests/test_jobs.py` after iteration 1.

### Changes

**`tests/test_jobs.py`** — sole file changed.

1. **Replaced `__new__` fixtures** — `_workspace()` and `_job()` now return `types.SimpleNamespace` objects instead of bypassing SQLAlchemy instrumentation via `Workspace.__new__` / `Job.__new__`. Pydantic v2 `model_validate` with `from_attributes=True` uses `getattr`, so `SimpleNamespace` works correctly.

2. **Replaced `patch("app.api.routes.jobs.get_session", ...)` with `app.dependency_overrides[get_session]`** — imported `get_session` from `app.db.session` and used FastAPI's `dependency_overrides` dict directly. Every test that needs a mock DB sets the override before the request and removes it in a `finally` block.

3. **`test_create_job_returns_201`** — temporarily replaces `jobs_module.Job` with a lambda returning the pre-built `SimpleNamespace` job (needed because the route calls `Job(...)` constructor). Restored in `finally`.

4. **`authed_client` fixture** — added `finally` block that also cleans up `get_session` override as a safety net.

5. **Removed stale imports** — `patch`, `Workspace`, and `Job` model class imports removed; `JobStatus` retained for enum value in fixtures.

## Files changed

- `tests/test_jobs.py`

## Files inspected but not changed

- `app/api/routes/jobs.py`
- `app/db/session.py`
- `app/schemas/job.py`
- `app/models/job.py`

## Verification commands

```
rg '__new__|patch("app.api.routes.jobs.get_session' tests/test_jobs.py
```

Expected: no matches.

## Known risks

- `jobs_module.Job` monkey-patch in `test_create_job_returns_201` is not thread-safe, but pytest-asyncio runs tests sequentially by default so this is acceptable.

## Final status

Ready for independent verification.
