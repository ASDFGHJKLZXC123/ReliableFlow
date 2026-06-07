# Capstone 6 — Docker / CI Implementation Log

**Date:** 2026-06-07
**Author:** Claude Code (implementer)

---

## What was done

Implemented the Docker / CI slice for Capstone 6. No app runtime code was modified.

---

## Files changed

| File | Action |
|------|--------|
| `Dockerfile` | Rewrote for reproducible builds using `uv sync --frozen --no-dev` against lockfile; selective COPY (pyproject.toml, uv.lock, alembic.ini, alembic/, app/) to improve layer caching |
| `docker-compose.yml` | Added healthchecks for postgres, redis, api, mock-receiver; added `migrate` service (profile-gated); converted `depends_on` to use `condition: service_healthy`; used YAML anchors to deduplicate env/depends config |
| `.dockerignore` | Created; excludes .git, tests, docs, __pycache__, .venv, .env |
| `.github/workflows/ci.yml` | Created; three jobs: `test` (with postgres+redis service containers, runs lint → migrate → pytest with coverage), `migration-check` (alembic heads + --sql dry-run), `docker-build` |
| `pyproject.toml` | Added `pytest-cov` to `[dependency-groups] dev` via `uv add --group dev pytest-cov` |
| `uv.lock` | Updated automatically by uv (added coverage 7.14.1 and pytest-cov 7.1.0) |
| `Makefile` | Added `coverage`, `docker-build`, `compose-config` targets; updated `.PHONY` list |

---

## Verification commands run

```
git diff --check
make lint
uv lock --check
docker compose config
docker build -t reliableflow:local .
```

---

## Successful checks

- `git diff --check` — no whitespace errors
- `make lint` (ruff check) — All checks passed
- `uv lock --check` — Resolved 39 packages, lockfile consistent
- `docker compose config` — Valid YAML, all services rendered correctly with healthchecks and depends_on conditions
- `docker build -t reliableflow:local .` — **SUCCESS**, built in ~5 s using cached base layer; 28 packages installed via uv from lockfile

---

## Failed checks

None.

---

## Caveat: pytest-cov dependency resolution

`uv add --group dev pytest-cov` resolved cleanly (coverage 7.14.1, pytest-cov 7.1.0). No hand-editing of uv.lock was required.

---

## Fix applied 2026-06-07: healthcheck URL correction

Both `api` and `mock-receiver` healthchecks previously called `/healthz`, which did not exist on either service.

**Changes made:**
- `docker-compose.yml`: updated `api` and `mock-receiver` healthcheck URLs from `/healthz` to `/health/live`
- `mock_receiver/app.py`: added `GET /health/live` endpoint returning `{"status": "ok"}` with HTTP 200

Verified with `git diff --check` (no whitespace errors) and `docker compose config` (valid).

---

## Known risks

- `migrate` service uses `profiles: [migrate]`; it will not start on plain `docker compose up`. Run with `docker compose --profile migrate up migrate` or `make migrate` (local).
- The CI `test` job runs `alembic upgrade head` against a live postgres service container, then runs pytest. Tests that assume a clean schema at import time will be fine; tests that modify schema state may interfere with each other if they share the same DB.

---

---

## Fix applied 2026-06-07: configurable host ports

Host-side ports are now driven by environment variables with the original values as defaults:

| Variable | Default | Maps to |
|---|---|---|
| `API_PORT` | 8000 | `api` container port 8000 |
| `POSTGRES_PORT` | 5432 | `postgres` container port 5432 |
| `REDIS_PORT` | 6379 | `redis` container port 6379 |
| `MOCK_RECEIVER_PORT` | 9000 | `mock-receiver` container port 9000 |

Internal service URLs (`DATABASE_URL`, `REDIS_URL`), healthcheck commands, and `depends_on` conditions all reference container ports and are unchanged.

**Alternate-port smoke test approach:** start the stack with overridden host ports and confirm the API responds on the alternate port:

```bash
API_PORT=8080 POSTGRES_PORT=5433 REDIS_PORT=6380 MOCK_RECEIVER_PORT=9001 docker compose up -d
curl http://localhost:8080/health/live   # should return {"status":"ok"}
```

**Verification commands run:** `git diff --check` — PASS; `docker compose config --quiet` — PASS.

**Files changed:** `docker-compose.yml` (4 host port bindings updated to use variable interpolation).

---

## Final status

**COMPLETE** — all files changed, all local verification commands passed, docker image built successfully.
