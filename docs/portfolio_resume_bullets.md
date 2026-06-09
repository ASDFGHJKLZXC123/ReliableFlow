# ReliableFlow -- Portfolio Resume Bullets

ReliableFlow is a backend platform for background job processing, webhook
delivery, and operational observability. Built through six capstones with
independent verification gates at each milestone. Python / FastAPI / PostgreSQL
/ Redis / Docker / GitHub Actions.

---

## Resume Bullets

**ReliableFlow -- Background Jobs and Webhook Delivery Platform (personal project)**

- Designed and built an async job-processing platform in Python (FastAPI,
  SQLAlchemy async, asyncpg) backed by PostgreSQL and Redis; implemented
  `SELECT ... FOR UPDATE SKIP LOCKED` row-level locking to support concurrent
  worker instances without application-level coordination.

- Implemented exponential-backoff retry logic (30 s / 2 min / 5 min / 15 min)
  with configurable jitter; jobs exceeding `max_attempts` are promoted to a
  dead-letter queue and can be manually replayed via a REST API.

- Built HMAC SHA-256 signed webhook delivery (`X-ReliableFlow-Signature:
  sha256=...`); receivers can verify signatures using `hmac.compare_digest`
  to prevent timing attacks; delivery attempt history is fully inspectable
  via API.

- Added a cron-expression scheduler with duplicate-run prevention: each
  scheduled run is identified by `schedule_id:run_time` stored as an
  idempotency key against a partial unique index; an `IntegrityError` catch
  provides a second guard on concurrent scheduler restart.

- Implemented request-ID middleware that generates a `req_`-prefixed random hex
  `X-Request-ID` (via `secrets.token_hex`) on every request that does not
  already carry one; client-supplied values are accepted and echoed unchanged;
  combined with structured JSON logging across the worker, scheduler, and
  webhook service, this enables end-to-end trace correlation in log aggregators.

- Added a workspace-scoped metrics endpoint (`GET /api/v1/metrics/summary`)
  returning aggregate job and webhook-delivery counts by status via SQL
  aggregates against the primary database -- no separate metrics store required.

- Wrote 204 tests covering auth, job CRUD, worker state-machine, retry math,
  webhook CRUD and HMAC signing, tenant isolation (cross-workspace 404 / empty
  results), schedule CRUD, dead-letter replay, observability middleware, and
  compiled `FOR UPDATE SKIP LOCKED` SQL inspection.

- Added a React + TypeScript admin dashboard portfolio artifact in
  `frontend/admin/` (Capstone 7) with seven operational pages: queue overview,
  jobs list, job detail, webhook endpoints, deliveries, dead-letter queue, and
  schedules. The dashboard supports runtime API-key entry stored in `localStorage`,
  mock/demo fallback data when no key is set, and Playwright screenshot coverage
  in `docs/screenshots` for route rendering and dead-letter replay behavior.

- Containerised the full system with a six-service Docker Compose
  (api / worker / scheduler / postgres / redis / mock-receiver) and a
  GitHub Actions CI pipeline with three jobs: lint + format-check +
  pytest-with-coverage, offline migration DDL review, and Docker image build.

- Enforced multi-tenant isolation through `workspace_id` foreign keys on all
  tables and application-layer idempotency race recovery (`IntegrityError`
  catch -> rollback -> tenant-scoped re-fetch) to handle concurrent duplicate
  requests without returning HTTP 500.

---

## Known Limitations (honest caveats for portfolio reviewers)

The following limitations are intentional scope deferrals, not unknown bugs.
They are documented here for transparency.

| Limitation | Detail |
|---|---|
| No live-DB concurrency proof | `FOR UPDATE SKIP LOCKED` behavior is verified via compiled SQL inspection (`postgresql.dialect()`) only; all tests use mocked async sessions -- no test exercises live row contention |
| No async webhook dispatcher poller | `deliver_webhook` is callable and tested; it is not wired to a background loop; replayed deliveries return to `pending` but are not auto-dispatched |
| Mocked test suite | All 204 tests use mocked/faked DB sessions and in-process `ASGITransport`; no live-DB or live-HTTP integration tests |
| Offline migration DDL only | `alembic upgrade head --sql` confirms DDL; no live-DB migration was run against a running PostgreSQL instance in CI |
| Single-stage Dockerfile with root user | Multi-stage build and non-root user not implemented |
| `actor_id=None` for replay audit events | `require_workspace` yields a `Workspace` object, not an `ApiKey`; extracting the API key UUID for audit attribution was deferred |
| No exactly-once delivery | ReliableFlow targets retry-safe idempotent delivery; duplicate deliveries are possible if a worker crashes after dispatching but before recording success |
| No Bearer auth alias | Auth uses `X-Api-Key` header only; `Authorization: Bearer` was considered and explicitly deferred |
| Scheduler IntegrityError race | On scheduler conflict, rollback reverts `next_run_at`; the schedule is retried on the next tick; one slot may be missed on race |
| No git tags | Release labels (v0.2-job-api through v0.6-scheduler-replay) are documentation labels only; no remote is configured |
