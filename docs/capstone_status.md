# ReliableFlow — Capstone Status

| Capstone | Scope | Status |
|---|---|---|
| 0 | API foundation: FastAPI, health endpoints (`/health/live`, `/health/ready`), Postgres + Redis connectivity checks, Alembic skeleton, Docker Compose backing services, Makefile, `.env.example`, project tooling | ✅ Complete |
| 1 | Workspace + API-key auth, `jobs` / `job_attempts` tables, job API (create / list / detail / cancel / retry), centralized job state machine, state-transition unit tests | ⬜ Planned |
| 2 | Worker service, PostgreSQL row-lock job claiming, retry/backoff, dead-letter queue, stuck-job recovery, worker integration tests | ⬜ Planned |
| 3 | Webhook endpoint CRUD, signed webhook delivery (HMAC SHA-256), delivery attempt history, retryable vs. permanent failure logic, mock receiver HMAC verification, contract tests | ⬜ Planned |
| 4 | Idempotency keys (unique index, duplicate-request deduplication, concurrency tests), scheduler service (cron parsing, recurring job creation) | ⬜ Planned |
| 5 | Request ID middleware, structured JSON logs, metrics summary endpoint, audit events, debugging writeups (`duplicate_webhook_delivery`, `stuck_job_recovery`, `tenant_isolation_bug`) | ⬜ Planned |
| 6 | Dockerfile + Docker Compose finalization (all services), GitHub Actions CI (lint / test / Docker build), README badges, architecture diagram, demo script, portfolio polish | ⬜ Planned |

## Capstone 0 Completion Notes

- Audit date: 2026-06-06
- Verified by independent sub-agent review against `BUILDING_PLAN.md` and `README.md`.
- `app/` has foundation package scaffolding in place (`__init__.py`, `main.py`, health endpoints). Model files, service modules, job worker modules, and Alembic migration version files are not implemented yet.
- Capstone 0 roughly covers BUILDING_PLAN Phase 1 (project scaffold and health). Capstone 1 maps to Phase 2 (auth) plus Phase 3 (job API). Remaining phases follow in Capstones 2–6.
- `worker` and `scheduler` Compose service definitions are placeholders; they start and exit immediately but perform no functional worker or scheduler work.
- `mock_receiver/app.py` and `scripts/seed.py` / `scripts/create_api_key.py` are non-functional stubs awaiting future capstone implementation.
