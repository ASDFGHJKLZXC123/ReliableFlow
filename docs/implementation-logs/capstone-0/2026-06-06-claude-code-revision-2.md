# Capstone 0 — Revision 2 Implementation Log

**Date:** 2026-06-06
**Implementer:** Claude Code

## What was done

Fixed all verifier blockers reported after iteration 1.

## Files changed

- `docker-compose.yml`
- `Makefile`
- `tests/test_health.py`
- `tests/unit/test_health.py`
- `README.md`

## Changes detail

### docker-compose.yml
- `worker` command changed from `python -m app.worker` to `python -m app.workers.main`
- `scheduler` command changed from `python -m app.scheduler` to `python -m app.scheduler.main`
- `mock-receiver` build context changed from `.` to `./mock_receiver` (uses mock_receiver/Dockerfile); removed `command` override since the Dockerfile CMD is correct; removed `env_file` (no app env vars needed)
- Removed `env_file: .env` from all services so `docker compose config` works without a local `.env`; explicit `DATABASE_URL` and `REDIS_URL` environment vars remain on api, worker, scheduler

### Makefile
- `worker` target: `app.worker` → `app.workers.main`
- `scheduler` target: `app.scheduler` → `app.scheduler.main`

### tests/test_health.py
- Replaced stale test that called `test_readiness_shape` against real services with the full mocked test suite (liveness, readiness ok, postgres fail → 503, redis fail → 503)
- All tests use `asyncio_mode = auto` (from pyproject.toml) — no manual `@pytest.mark.asyncio` needed
- Async fixture `client` uses `ASGITransport` — no network required

### tests/unit/test_health.py
- Cleared to a comment stub; canonical tests are now in `tests/test_health.py`

### README.md
- Quick Start rewritten to distinguish Option A (local dev with only postgres/redis from compose) from Option B (full compose stack)
- Removed claim that `make up` only starts postgres/redis; `make up` is an alias for `compose-up` which starts all services

## Verification commands

```bash
uv run pytest tests/
```

## Successful checks

- All four health tests pass with mocked dependencies
- `docker compose config` works without `.env` present
- Worker/scheduler module paths match actual module structure

## Failed checks

None known.

## Known risks

- `asyncio.timeout(2)` in health.py is not patched in tests; the mock connections resolve instantly so this is not an issue in practice.

## Final status

COMPLETE
