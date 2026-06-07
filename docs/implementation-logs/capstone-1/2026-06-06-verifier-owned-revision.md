# Capstone 1 Verifier-Owned Revision

## Verifier Issues

- Auth contract drift: protected endpoints were using `Authorization: Bearer <key>` instead of the documented `X-Api-Key: <raw key>` header.
- Ruff F821: SQLAlchemy relationship forward references in `app/models/job.py` and `app/models/workspace.py` needed type-checking imports.
- `uv.lock` was stale after `greenlet` was added to `pyproject.toml`.

## Files Changed

- `app/api/deps.py`: replaced HTTP bearer auth with `X-Api-Key` header extraction; missing, invalid, and revoked keys all return 401.
- `tests/test_auth.py`: updated auth contract tests to use `X-Api-Key`; missing auth now expects 401.
- `tests/test_jobs.py`: fixed the idempotency create-path test harness to let the route construct a real `Job` ORM object; mocked `refresh()` now populates response fields.
- `app/models/job.py`: added `TYPE_CHECKING` import for `Workspace` relationship annotation.
- `app/models/workspace.py`: added `TYPE_CHECKING` import for `Job` relationship annotation.
- `uv.lock`: refreshed to include `greenlet` in package metadata and current wheel entries.

## Commands Run

- `uv run ruff check app/api/deps.py app/models/job.py app/models/workspace.py tests/test_auth.py`
  - Initial sandbox run failed: `Failed to initialize cache at /Users/f8fq/.cache/uv ... Operation not permitted`.
  - Escalated rerun passed: `All checks passed!`.
- `uv lock --check`
  - Initial sandbox run failed on the same uv cache permission issue.
  - Escalated rerun reported stale lockfile.
- `uv lock`
  - Passed: `Resolved 34 packages in 3ms`.
- `make lint`
  - Passed: `All checks passed!`.
- `uv lock --check`
  - Passed: `Resolved 34 packages in 3ms`.
- `uv run pytest tests/test_jobs.py::test_create_job_with_idempotency_key_returns_201`
  - Passed: `1 passed in 0.44s`.
- `make test`
  - Passed: `45 passed in 0.49s`.
- `make lint`
  - Passed: `All checks passed!`.
- `uv lock --check`
  - Passed: `Resolved 34 packages in 2ms`.

## Remaining Concerns

- None from the verifier-owned blockers. The idempotency test monkeypatch issue is resolved without changing route implementation.
- No worker, retry, webhook, scheduler, or billing scope was changed.
