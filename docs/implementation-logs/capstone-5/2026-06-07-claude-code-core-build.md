# Capstone 5 Core Build Implementation Log

- Date: 2026-06-07
- Pass type: Core Build
- Status: COMPLETE

---

## 1. What Was Done

Implemented all Capstone 5 deliverables per the Pre-Build contract in
`docs/implementation-logs/capstone-5/2026-06-07-capstone-5-start.md`.

### New source files

| File | Description |
|---|---|
| `app/models/schedule.py` | ScheduledJob ORM model + idx_scheduled_jobs_due index |
| `app/models/audit.py` | AuditEvent ORM model |
| `app/schemas/schedule.py` | Pydantic v2 ScheduleCreate/Update/Read/ListRead schemas with croniter cron validation |
| `app/schemas/audit.py` | AuditEventRead schema |
| `app/services/schedule_service.py` | compute_next_run(cron_expression, from_dt) -- no-drift helper |
| `app/services/audit_service.py` | write_audit_event() helper (adds AuditEvent to session without committing) |
| `app/api/routes/schedules.py` | POST/GET/GET-detail/PATCH/DELETE /api/v1/schedules |
| `app/api/routes/dead_letter.py` | GET /api/v1/dead-letter/jobs; POST /api/v1/dead-letter/jobs/{job_id}/replay; GET /api/v1/dead-letter/webhooks; POST /api/v1/dead-letter/webhooks/{delivery_id}/replay |
| `app/scheduler/main.py` | Replaced placeholder; async poll loop + process_one_schedule + process_due_schedules |
| `alembic/versions/0004_capstone5_scheduler_replay.py` | Migration chained from 0003; adds scheduled_jobs + audit_events |

### Modified files

| File | Change |
|---|---|
| `app/models/__init__.py` | Registered ScheduledJob, AuditEvent |
| `app/models/workspace.py` | Added scheduled_jobs, audit_events relationships with back_populates |
| `app/main.py` | Mounted schedules_router and dead_letter_router |
| `app/services/transitions.py` | Added dead_letter -> pending to VALID_TRANSITIONS |
| `pyproject.toml` | Added croniter dependency |
| `uv.lock` | Updated by uv add croniter (croniter 6.2.2, python-dateutil, six) |
| `tests/test_worker.py` | Updated test_dead_letter_has_no_exits to reflect new transition |
| `tests/test_transitions.py` | Updated two tests to reflect dead_letter -> pending as valid |
| `docs/capstone_status.md` | Added Capstone 5 Core Build in-progress notes |

### New test files

| File | Tests |
|---|---|
| `tests/test_schedules.py` | 13 tests: schedule CRUD, invalid cron, cross-tenant 404 |
| `tests/test_scheduler_service.py` | 12 tests: compute_next_run, process_one_schedule, duplicate prevention, drift invariant, audit event |
| `tests/test_dead_letter.py` | 16 tests: job/webhook list and replay, not-found, cross-tenant, non-dead-letter 409 |

---

## 2. Implementation Decisions

### dead_letter -> pending transition

The Pre-Build log stated "dead_letter -> pending is already in VALID_TRANSITIONS" but inspection
of app/services/transitions.py showed `JobStatus.dead_letter: set()`. The dead-letter replay
feature is explicitly in Capstone 5 scope and requires this transition.

Decision: add `dead_letter -> pending` to VALID_TRANSITIONS. Updated two parametrized tests
in test_transitions.py and one test in test_worker.py that asserted dead_letter was terminal.
The new test naming makes the intent clear (replay-specific valid path vs. other invalid paths).

### Webhook replay attempt_count

Decision: reset attempt_count to 0 on replay (not continue from existing count).

Rationale: when a dead-letter webhook is replayed, the operator explicitly chose to retry.
Continuing from an exhausted count (e.g., 5/5) would mean the first retry immediately
re-dead-letters the delivery if it fails. Resetting to 0 gives the full configured retry budget.

Documented in inline comment in app/api/routes/dead_letter.py and tested in
tests/test_dead_letter.py::test_replay_dead_letter_webhook_resets_to_pending.

### next_run_at computation (no-drift invariant)

compute_next_run(cron_expression, from_dt) always uses the scheduled_run_time as the base
(not now()). This means:
- If the scheduler restarts and re-processes the same slot, next_run_at is computed from the
  same scheduled_run_time, producing the same result.
- Drift is prevented: a slow poll that runs 30s late does not cause the next slot to be 30s late.

Tested in TestComputeNextRun::test_same_base_always_gives_same_result and
TestProcessOneSchedule::test_no_drift_invariant.

### Scheduler duplicate prevention

Two-level protection:
1. Pre-check: query for existing Job with matching idempotency_key before inserting.
   Covers the restart case (scheduler stopped mid-flight).
2. IntegrityError recovery: if the pre-check passes but a concurrent insert wins the race,
   the IntegrityError is caught, rollback called, and False returned.
   The schedule is NOT advanced on IntegrityError; on the next tick, the pre-check finds the
   existing job and advances the schedule cleanly.

The scheduler opens a fresh AsyncSessionLocal per tick (in run_scheduler). All schedules within
a tick share the same session in process_due_schedules.

### actor_id in audit events

All replay audit events have actor_type="api_key" but actor_id=None.
The require_workspace dependency returns a Workspace object, not the APIKey.
Getting the APIKey UUID would require a separate dependency or changing require_workspace.
This is a documented caveat; a future capstone can add actor_id resolution if needed.

---

## 3. Tests Added

Total: 171 (130 baseline + 41 new)

New breakdown:
- tests/test_schedules.py: 13 tests
- tests/test_scheduler_service.py: 12 tests
- tests/test_dead_letter.py: 16 tests

Modified (count unchanged, behavior updated):
- tests/test_transitions.py: 2 tests updated
- tests/test_worker.py: 1 test renamed/updated

All tests use mocked/faked AsyncSession -- no live DB.

---

## 4. Verification Command Results

| Command | Result |
|---|---|
| `git diff --check` | PASS -- exit 0 |
| `make lint` | PASS -- All checks passed! (ruff) |
| `make test` | PASS -- 171 passed |
| `uv lock --check` | PASS -- Resolved 37 packages |
| `uv run alembic heads` | PASS -- single head 0004 |
| `uv run alembic upgrade head --sql` | PASS -- DDL for scheduled_jobs and audit_events printed |
| `uv run pytest tests/test_schedules.py tests/test_scheduler_service.py tests/test_dead_letter.py` | PASS -- 41 passed |
| import checks (ScheduledJob, AuditEvent, schedule router, dead-letter router, scheduler service) | PASS |

---

## 5. Caveats

- Tests are mocked/faked only; no live-DB proof.
- Migration DDL verified offline only; no live-DB migration run.
- actor_id=None for all replay audit events (require_workspace returns Workspace, not APIKey).
- Scheduler IntegrityError case does NOT advance next_run_at immediately after rollback; the
  schedule is advanced on the subsequent tick when the pre-check finds the existing job.
  This means at most one extra no-op poll per duplicate event. FOR UPDATE SKIP LOCKED
  concurrency proof is deferred to Capstone 6.
- No async webhook dispatcher poller.
- No exactly-once delivery guarantee.
- X-Api-Key remains the only auth mechanism; no Bearer alias.
- Observability (request_id, structured logs, metrics endpoint, debugging docs) is Capstone 6.
- No rate limiting or admin dashboard.
- dead_letter -> pending transition addition is a deliberate Capstone 5 change required for
  replay; it is not a bug fix to locked Capstone 4 code.

---

## 6. Deliberate Deviations from Pre-Build Log

1. VALID_TRANSITIONS: Pre-Build stated "dead_letter -> pending is already in VALID_TRANSITIONS"
   (section 3.7). This was incorrect; added as part of Core Build. No behavioral contradiction
   with any locked capstone feature -- dead_letter had no replay mechanism before.

2. schedule_service.py scope: Pre-Build listed app/services/schedule_service.py as a new file.
   Only compute_next_run was placed there (not a full CRUD service); CRUD logic lives directly
   in the route handler, consistent with how jobs and webhook routes are structured.

3. dead_letter_service.py: Pre-Build listed this file but it was not needed. All dead-letter
   logic is thin enough to live directly in the route (same pattern as existing routes).

---

## 7. Files Changed Summary

New (14):
- app/models/schedule.py
- app/models/audit.py
- app/schemas/schedule.py
- app/schemas/audit.py
- app/services/schedule_service.py
- app/services/audit_service.py
- app/api/routes/schedules.py
- app/api/routes/dead_letter.py
- app/scheduler/main.py (replaced placeholder)
- alembic/versions/0004_capstone5_scheduler_replay.py
- tests/test_schedules.py
- tests/test_scheduler_service.py
- tests/test_dead_letter.py
- docs/implementation-logs/capstone-5/2026-06-07-claude-code-core-build.md (this file)

Modified (8):
- app/models/__init__.py
- app/models/workspace.py
- app/main.py
- app/services/transitions.py
- pyproject.toml
- uv.lock
- tests/test_worker.py
- tests/test_transitions.py
- docs/capstone_status.md
