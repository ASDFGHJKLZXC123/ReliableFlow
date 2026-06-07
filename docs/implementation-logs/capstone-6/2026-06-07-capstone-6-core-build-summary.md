# Capstone 6 — Core Build Summary (Pre-Verification)

- **Date:** 2026-06-07
- **Status:** Implementation complete — awaiting independent verifier sign-off. No lock tag yet.

---

## Roles

| Role | Agent | What they did |
|------|-------|---------------|
| Orchestrator | Codex | Coordinated milestone scope, ran local verification checks, reviewed outputs |
| Implementer | Claude Code | Wrote all new code (see areas below) |
| Verifier | _pending_ | Independent verification not yet performed |

---

## What Was Implemented

**Request ID / Trace context**
- `app/core/request_context.py` — `ContextVar`-based request-id store
- `app/main.py` — middleware injects `X-Request-ID` on every request/response

**Structured JSON logging**
- `app/core/logging.py` — JSON formatter, replaces plain `logging.basicConfig`
- Worker, scheduler, and webhook delivery paths emit structured correlation fields (`job_id` / `delivery_id`) in log records

**Metrics endpoint**
- `app/api/routes/metrics.py` — `GET /api/v1/metrics/summary` returning JSON counters

**Docker / CI**
- `Dockerfile` — updated
- `docker-compose.yml` — all service ports made configurable via env vars (`API_PORT`, `POSTGRES_PORT`, `REDIS_PORT`, `MOCK_RECEIVER_PORT`)
- `.github/` — CI workflow added
- `.dockerignore` — added

**Debugging docs**
- `docs/debugging/duplicate-webhook-delivery.md`
- `docs/debugging/stuck-running-job.md`
- `docs/debugging/tenant-isolation-bug.md`
- (Deleted old snake_case duplicates: `duplicate_webhook_delivery.md`, `stuck_job_recovery.md`, `tenant_isolation_bug.md`)

---

## Key Files Changed by Area

| Area | Files |
|------|-------|
| Request-ID middleware | `app/core/request_context.py`, `app/main.py` |
| Structured logging | `app/core/logging.py`, `app/services/worker.py`, `app/services/transitions.py`, `app/services/webhook_delivery_service.py` |
| Metrics | `app/api/routes/metrics.py`, `app/main.py` |
| Config | `app/core/config.py` |
| Docker / CI | `Dockerfile`, `docker-compose.yml`, `.dockerignore`, `.github/` |
| Tests | `tests/test_metrics.py`, `tests/test_request_id.py` |
| Debugging docs | `docs/debugging/duplicate-webhook-delivery.md`, `docs/debugging/stuck-running-job.md`, `docs/debugging/tenant-isolation-bug.md` |

---

## Verification Results (orchestrator-run, 2026-06-07)

| Check | Result |
|-------|--------|
| `git diff --check` | PASS |
| `make format-check` | PASS (69 files already formatted) |
| `make lint` | PASS |
| `make test` | PASS — 193 passed |
| `make coverage` | PASS — 193 passed, 90% total |
| `uv lock --check` | PASS (39 packages) |
| `uv run alembic heads` | PASS — head at `0004` |
| `uv run alembic upgrade head --sql` | PASS |
| `docker compose config --quiet` | PASS |
| `docker compose build` | PASS |
| `make docker-build` | PASS |
| Live smoke test | PASS — `GET /health/live` and `GET /health/ready` both returned `ok` |

**Smoke test ports used** (default ports 5432 / 6379 / 8000 were occupied on host):

```
API_PORT=18080  POSTGRES_PORT=15432  REDIS_PORT=16379  MOCK_RECEIVER_PORT=19090
```

Compose stack was removed after the smoke test.

---

## Known Gaps / Risks

- Independent verifier has not yet reviewed this milestone.
- No Capstone 6 / v0.7 git tag or lock yet; lock step is blocked on verifier sign-off per workflow rules.
