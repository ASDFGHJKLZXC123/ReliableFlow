# Capstone 5 Pre-Build Start Log

- Date: 2026-06-07
- Pass type: Pre-Build (docs only -- no source, tests, migrations, schemas, services, routes, config, commit, or tag)
- Status: IN PROGRESS -- planning only

---

## 1. Existing Baseline (Capstone 4 locked state)

| Area | State |
|---|---|
| Git tag / release label | v0.5-saas-hardening (no git tag; lock commit boundary only) |
| Test count | 130 (45 + 35 + 37 + 13) |
| Migration head | 0003 (single head) |
| Auth | X-Api-Key header; SHA-256 hashed storage; api_keys.is_revoked flag; 401 on missing/invalid/revoked |
| Idempotency | Application-layer check + IntegrityError recovery; partial unique index (workspace_id, idempotency_key) on jobs |
| Tenant isolation | workspace_id FK on jobs, webhook_endpoints, webhook_deliveries, webhook_delivery_attempts; 11 isolation tests |
| Worker | app/workers/main.py -- async poll loop, SIGTERM/SIGINT graceful shutdown, basic Python logging (not structured JSON) |
| Webhook dispatcher | deliver_webhook() is the canonical dispatch function; no async poller wired; deliveries stored but not auto-dispatched |
| Dead-letter (jobs) | Jobs exceeding max_attempts promoted to dead_letter status; no replay endpoint yet |
| Dead-letter (webhooks) | WebhookDelivery reaches dead_letter status; no replay endpoint yet |
| Scheduler service | docker-compose.yml placeholder; starts and exits immediately; no scheduler logic |
| audit_events table | Not implemented |
| Observability | No request_id middleware; no structured JSON logs; no metrics endpoint; existing worker uses basic Python logging only |

---

## 2. Conflict Reconciliation: What Belongs in Capstone 5

### The drift

Current README milestones table (row 5):

```
| 5 | Observability, structured logs, metrics summary endpoint, audit events, debugging writeups |
```

Current docs/capstone_status.md (row 5):

```
| 5 | Request ID middleware, structured JSON logs, metrics summary endpoint, audit events, debugging writeups (...) |
```

### Authoritative sources

- docs/ReliableFlow_Build_Workflow.md, Capstone 5 section: "Scheduler + Dead-Letter Replay" -- scheduled_jobs table, schedule CRUD, scheduler service, duplicate prevention, dead-letter job replay, dead-letter webhook replay, audit log for replay and scheduler-create actions.
- /Users/f8fq/Downloads/ReliableFlow_Building_Plan.md, Phase 8: Scheduler (scheduled_jobs table, schedule CRUD, cron parsing, scheduler loop, idempotency key for scheduled execution). Phase 9: Observability (request_id middleware, structured JSON logs, metrics endpoint, audit events, debugging docs).

Both primary planning documents agree: Scheduler + dead-letter replay = Capstone 5; observability = later.

### Resolution (adopted)

Capstone 5 scope: scheduled_jobs model/table, schedule CRUD API, scheduler service (poll loop), duplicate prevention for scheduled runs (idempotency key = schedule_id + ':' + scheduled_run_time), dead-letter job replay endpoint, dead-letter webhook replay endpoint, audit_events table and service for replay and scheduler-create actions.

Capstone 6 scope (moved from stale README/capstone_status description): request_id middleware, structured JSON logs, GET /api/v1/metrics/summary endpoint, debugging writeups (duplicate_webhook_delivery.md, stuck_job_recovery.md, tenant_isolation_bug.md), Docker Compose finalization, GitHub Actions CI, README badges, architecture diagram, portfolio polish.

Exception: the existing worker Python logging baseline (print-style + basic logging calls from Capstone 2) is not touched. It stays as-is. Capstone 5 does not add or remove it.

### Explicit deferrals out of Capstone 5

- request_id middleware -> Capstone 6
- Structured JSON log format -> Capstone 6
- GET /api/v1/metrics/summary -> Capstone 6
- Debugging writeup docs -> Capstone 6
- Docker Compose finalization (all services fully wired) -> Capstone 6
- GitHub Actions CI -> Capstone 6
- Live-DB concurrency proof (FOR UPDATE SKIP LOCKED) -> Capstone 6
- Async webhook dispatcher poller -> Capstone 6 or later
- Bearer alias for X-Api-Key -> future capstone if chosen
- rate-limit middleware -> Capstone 6 or later

---

## 3. Scoped Deliverables (Capstone 5 only)

### 3.1 scheduled_jobs table + ORM model

Columns per Building Plan section 8.9:

```
id UUID PRIMARY KEY
workspace_id UUID REFERENCES workspaces(id)
name TEXT NOT NULL
job_type TEXT NOT NULL
cron_expression TEXT NOT NULL
payload_template_json JSONB NOT NULL
is_active BOOLEAN NOT NULL DEFAULT true
last_run_at TIMESTAMPTZ NULL
next_run_at TIMESTAMPTZ NOT NULL
created_at TIMESTAMPTZ NOT NULL
updated_at TIMESTAMPTZ NOT NULL
```

Recommended index (Building Plan section 8.11):

```
idx_scheduled_jobs_due ON scheduled_jobs (is_active, next_run_at)
```

### 3.2 audit_events table + ORM model (scoped to replay and scheduler-create actions)

Columns per Building Plan section 8.10:

```
id UUID PRIMARY KEY
workspace_id UUID REFERENCES workspaces(id)
actor_type TEXT NOT NULL  -- api_key/system
actor_id UUID NULL
event_type TEXT NOT NULL
entity_type TEXT NOT NULL
entity_id UUID NOT NULL
metadata_json JSONB NULL
created_at TIMESTAMPTZ NOT NULL
```

Scope constraint: audit_events rows are written only by replay and scheduler-job-create paths in Capstone 5. No broader audit instrumentation is added until Capstone 6 or later.

### 3.3 Alembic migration 0004

Chains from 0003. Adds scheduled_jobs and audit_events tables with all indexes.

### 3.4 Pydantic v2 schemas

- ScheduleCreate, ScheduleRead, ScheduleUpdate
- AuditEventRead

### 3.5 Schedule CRUD API routes

```
POST   /api/v1/schedules
GET    /api/v1/schedules
GET    /api/v1/schedules/{schedule_id}
PATCH  /api/v1/schedules/{schedule_id}
DELETE /api/v1/schedules/{schedule_id}
```

All routes require X-Api-Key auth and filter by workspace_id.

### 3.6 Scheduler service

app/scheduler/main.py -- async poll loop:

1. Find scheduled_jobs where is_active = true and next_run_at <= now().
2. Create a Job from payload_template_json.
3. Set idempotency_key = schedule_id + ':' + scheduled_run_time (anti-duplicate rule).
4. Update last_run_at on the schedule.
5. Compute and store next_run_at using cron_expression.
6. Write one audit_event row (entity_type=schedule, event_type=scheduled_job_created).
7. Graceful SIGTERM/SIGINT shutdown (same pattern as app/workers/main.py).

Cron parsing dependency: croniter (to be added to pyproject.toml).

### 3.7 Dead-letter job replay

```
GET   /api/v1/dead-letter/jobs
POST  /api/v1/dead-letter/jobs/{job_id}/replay
```

Replay transitions job from dead_letter -> pending via the existing transitions service (dead_letter -> pending is already in VALID_TRANSITIONS). Writes one audit_event row (entity_type=job, event_type=dead_letter_job_replayed).

### 3.8 Dead-letter webhook replay

```
GET   /api/v1/dead-letter/webhooks
POST  /api/v1/dead-letter/webhooks/{delivery_id}/replay
```

Replay resets WebhookDelivery to pending, clears attempt_count, sets next_attempt_at = now(). Writes one audit_event row (entity_type=webhook_delivery, event_type=dead_letter_webhook_replayed).

---

## 4. Expected New Files

Source:

```
app/models/schedule.py          -- ScheduledJob ORM model
app/models/audit.py             -- AuditEvent ORM model
app/schemas/schedule.py         -- Pydantic schemas
app/schemas/audit.py            -- AuditEventRead schema
app/services/schedule_service.py
app/services/audit_service.py
app/services/dead_letter_service.py
app/scheduler/main.py           -- scheduler poll loop
app/scheduler/__init__.py
app/api/routes/schedules.py
app/api/routes/dead_letter.py
alembic/versions/0004_capstone5_scheduler_replay.py
```

Touched/updated (not new):

```
app/models/__init__.py          -- register new models
app/main.py                     -- mount new routers
pyproject.toml                  -- add croniter dependency
uv.lock                         -- updated by uv sync
```

Docs:

```
docs/implementation-logs/capstone-5/2026-06-07-capstone-5-start.md   -- this file
```

---

## 5. Tests to Add (target: ~20 new tests, ~150 total)

| Test file | Coverage |
|---|---|
| tests/test_schedules.py | POST/GET/PATCH/DELETE schedule CRUD; workspace isolation; 400 on invalid cron |
| tests/test_scheduler_service.py | scheduler creates due job; scheduler does not duplicate job after restart (idempotency_key collision returns existing job, not error); next_run_at is advanced; audit event written |
| tests/test_dead_letter.py | list dead-letter jobs; replay dead-letter job (status -> pending); list dead-letter webhooks; replay dead-letter webhook (status -> pending); audit event written on each replay |

All tests use mocked/faked DB sessions consistent with Capstones 1-4 (no live-DB integration test).

---

## 6. Proof Commands (to run after Core Build)

```bash
git diff --cached --check
git diff --check
make lint
make test
uv lock --check
uv run alembic heads          # expect single head 0004
uv run alembic upgrade head --sql   # expect DDL for scheduled_jobs and audit_events
uv run pytest tests/test_schedules.py tests/test_scheduler_service.py tests/test_dead_letter.py
```

---

## 7. Non-Goals for Capstone 5

The following will NOT be implemented in Capstone 5:

- request_id middleware
- Structured JSON log format (python-json-logger or similar)
- GET /api/v1/metrics/summary
- Debugging writeup docs (docs/debugging/*.md)
- Docker Compose finalization / all services wired
- GitHub Actions CI
- Live-DB integration tests
- Async webhook dispatcher poller
- Bearer / Authorization header alias
- Rate-limit middleware
- Admin dashboard
- OpenTelemetry tracing

---

## 8. Revision Candidates (known going in)

- croniter version pin: need to verify croniter compatibility with Python 3.13 before adding to pyproject.toml.
- Scheduler anti-duplicate: the idempotency_key collision path (IntegrityError recovery added in Capstone 4) should handle duplicate scheduled runs without additional code. Verify that the existing IntegrityError recovery in app/api/routes/jobs.py is reachable from the scheduler service; if not, extract into a shared helper.
- AuditEvent actor_id column: at Capstone 5, replay actors are always an api_key UUID (from the authenticated workspace context). actor_type='system' is used only by the scheduler service, which has no api_key UUID.
- Webhook replay reset: need to confirm whether resetting attempt_count to 0 is correct or whether it should continue from the existing count. Decision to make at Core Build time; document the choice in the Proof Work log.
- next_run_at computation: croniter.get_next() returns the next occurrence after a given datetime. The scheduler should compute next_run_at from the actual scheduled_run_time (not from now()) to avoid drift. Document this invariant.

---

## 9. Known Deferrals Carried Forward from Capstone 4

- Async webhook dispatcher poller not wired; deliveries still stored but not auto-dispatched.
- FOR UPDATE SKIP LOCKED live-DB concurrency proof deferred to Capstone 6.
- Migration DDL verified offline only; no live-DB migration run.
- worker DEFAULT_HANDLERS does not include webhook.send.
- recover_stuck_jobs does not charge attempt_count; intentional per Capstone 2 spec.
- X-Api-Key auth header (not Bearer); documented in docs/api_key_auth.md.
- No ON CONFLICT clause in job creation; application-layer IntegrityError recovery only.
- app/services/job_status.py compatibility re-export retained; removal deferred.

---

## 10. Auth Contract (preserved from Capstone 4)

X-Api-Key header is the canonical auth mechanism. All new Capstone 5 routes (schedules, dead-letter) require X-Api-Key with the same dependency used in jobs and webhook routes. Authorization: Bearer alias is not added.

---

## 11. Caveats

- No source, test, migration, schema, service, route, config, commit, or tag exists yet.
- Nothing is implemented. This log documents planning intent only.
- All test counts are estimates; final counts depend on Core Build implementation.
- Observability scope (request_id, structured logs, metrics, debugging docs) has been deliberately reassigned to Capstone 6. The README and capstone_status rows will reflect this.
- The existing worker basic Python logging baseline (Capstone 2) is not changed or removed.
- croniter is not yet in pyproject.toml; it will be added in Core Build.
- Cron expression validation (400 on malformed expression) should be handled in the Pydantic schema layer using a croniter.is_valid() check.

---

## 12. Files Changed in This Pre-Build Pass

```
docs/implementation-logs/capstone-5/2026-06-07-capstone-5-start.md  -- created (this file)
README.md                                                             -- milestones table row 5 and 6 updated
docs/capstone_status.md                                               -- Capstone 5 and 6 rows updated
```

No source, test, migration, schema, service, route, config, pyproject, or uv.lock files were touched.

---

## 13. Command Results

```
git status --short   -- see section below
git diff --check     -- see section below
```

Results reported after file writes complete (see end of log).

---

## 14. Final Status

Pre-Build planning pass complete. Scope is locked per this log. Ready for Core Build.

Deliverable target: v0.6-scheduler-replay
