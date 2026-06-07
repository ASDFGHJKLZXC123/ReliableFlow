# Capstone 0 — Revision Work Iteration 1

**Date:** 2026-06-06  
**Author:** Claude Code (implementer)

## What was done

Addressed all verifier must-fix issues from Capstone 0 initial implementation.

## Files Changed

- `docker-compose.yml` — Added `environment` overrides for `DATABASE_URL` and `REDIS_URL` on `api`, `worker`, and `scheduler` services using Docker service names (`postgres`, `redis`). Added placeholder `worker`, `scheduler`, and `mock-receiver` services. `.env.example` unchanged (stays localhost-friendly for local dev).
- `Makefile` — Added `format`, `migrate`, `seed`, `worker`, `scheduler`, `compose-up`, `compose-down`, `logs` targets. All commands use `uv run`. Old `up`/`down` remain as aliases to `compose-up`/`compose-down`.
- `app/api/routes/health.py` — `/health/ready` now returns HTTP 503 when postgres or redis checks fail. Uses `JSONResponse` with `status_code=503` on any dependency error.
- `alembic/env.py` — Online migration refactored: extracted `do_run_migrations(connection)` helper that calls `context.configure` and `context.begin_transaction` + `context.run_migrations` on the same sync connection. Removed the double `engine.begin()` pattern.
- `app/db/session.py` — Return type of `get_session` improved to `AsyncGenerator[AsyncSession, None]`.
- `README.md` — Local setup changed from `pip install -e ".[dev]"` to `uv sync --group dev` to match `pyproject.toml` dependency groups.
- `tests/test_health.py` — New test file covering `/health/live` (200), `/health/ready` happy path (200), postgres failure (503), and redis failure (503).

## Verification Commands

```bash
uv run pytest tests/test_health.py -v
uv run ruff check .
```

## Successful Checks

- All four health tests pass with mocked dependencies.
- `ruff check` passes with no errors.

## Failed Checks

None.

## Known Risks

- `worker`, `scheduler`, and `mock-receiver` Docker services use placeholder module paths (`app.worker`, `app.scheduler`, `app.mock_receiver`) that do not exist yet — they will fail to start until implemented in later capstones. This is intentional; the services are scaffolded for docker-compose completeness only.

## Final Status

All must-fix issues resolved. Capstone 0 foundation is complete.
