# Capstone 5 Lock-Gate Documentation Pass

- Date: 2026-06-07
- Role: Lock-gate documentation and final lock attribution (docs only; no source/test/migration/schema/service/route/config changes)
- Status: **LOCKED -- v0.6-scheduler-replay (2026-06-07), Franklin PASS**
- Release label: **v0.6-scheduler-replay** (documentation lock-boundary label only; no git tag created or planned in this workflow)

> Final independent lock-gate verifier Franklin passed the command gate on 2026-06-07. Capstone 5
> is locked at this documentation boundary. No git tag was created.

---

## What Was Done

Wrote this lock-gate log and updated `README.md` and `docs/capstone_status.md` to reflect:

- All prerequisite passes complete through Portfolio Work (see Verifier Chain below).
- Portfolio Work is verified PASS (Socrates, 2026-06-07).
- Final independent lock-gate passed (Franklin PASS, 2026-06-07).
- Capstone 5 is LOCKED as `v0.6-scheduler-replay`.
- Release label is `v0.6-scheduler-replay`, a documentation label only; no git tag was
  created and none is planned in this workflow.
- No source, test, migration, schema, service, route, config, pyproject, or uv.lock files were
  touched in this pass.

---

## Scope Delivered (Capstone 5)

1. **`scheduled_jobs` table + `ScheduledJob` model** -- `app/models/schedule.py`, registered in
   `app/models/__init__.py`; migration `0004` (`alembic/versions/0004_capstone5_scheduler_replay.py`).
   Per-workspace cron schedules with enable/disable and `next_run_at` computed on creation.

2. **Schedule CRUD API** -- `app/api/routes/schedules.py`, mounted at prefix `/api/v1/schedules`:
   - `POST /api/v1/schedules` (201 create)
   - `GET /api/v1/schedules` (list)
   - `GET /api/v1/schedules/{schedule_id}` (detail)
   - `PATCH /api/v1/schedules/{schedule_id}` (update / enable / disable / rename)
   - `DELETE /api/v1/schedules/{schedule_id}` (204)

   All CRUD logic lives in the route module. `app/services/schedule_service.py` exposes only
   `compute_next_run(cron_expression, from_dt)`; it does not contain CRUD.

3. **Scheduler poll loop with duplicate-run prevention** -- `app/scheduler/main.py` polls active
   schedules and creates a `Job` row using the idempotency key
   `schedule_id:scheduled_run_time` (ISO-8601). An application-layer pre-check plus the partial
   unique index on `(workspace_id, idempotency_key)` prevent duplicate job creation; an
   `IntegrityError` catch is the second guard. `next_run_at` is computed from
   `scheduled_run_time` (not `now()`) to avoid drift.

4. **Dead-letter job replay** -- `app/api/routes/dead_letter.py`, mounted at prefix
   `/api/v1/dead-letter`:
   - `GET /api/v1/dead-letter/jobs` (list dead-letter jobs)
   - `POST /api/v1/dead-letter/jobs/{job_id}/replay` (transition `dead_letter -> pending`, reset
     `attempt_count` to 0, write audit event; 409 if the job is not in `dead_letter` status)

5. **Dead-letter webhook replay** -- in the same route module:
   - `GET /api/v1/dead-letter/webhooks` (list dead-letter deliveries)
   - `POST /api/v1/dead-letter/webhooks/{delivery_id}/replay` (reset delivery to `pending`,
     `attempt_count=0`, write audit event)

6. **`audit_events` table** -- `app/models/audit.py`, `app/services/audit_service.py`,
   `app/schemas/audit.py`; migration `0004`. Records `scheduled_job_created`
   (actor_type=system), `dead_letter_job_replayed`, and `dead_letter_webhook_replayed`
   (actor_type=api_key) with `entity_type`, `entity_id`, `workspace_id`, and optional
   `metadata_json`.

7. **Transition support** -- `app/services/transitions.py` adds `dead_letter -> pending`
   (required for replay).

8. **Tests** -- 171 total. Targeted Capstone 5 tests: `tests/test_schedules.py` (13 schedule
   CRUD), `tests/test_dead_letter.py` (14 dead-letter route), `tests/test_scheduler_service.py`
   (12 scheduler service), plus tests added to `tests/test_transitions.py` and
   `tests/test_worker.py`.

9. **Proof + portfolio docs** -- `scripts/capstone5_demo_flow.sh`, README Portfolio Highlights
   (Capstone 5), and the Capstone 5 implementation logs.

Observability (request_id middleware, structured JSON logs, metrics endpoint) is **not** in
Capstone 5; it remains Capstone 6.

---

## Files Changed or Inspected across Capstone 5

**New source / migration / schema / service / route / test files (Capstone 5 deliverables;
not modified in this docs pass):**

- `alembic/versions/0004_capstone5_scheduler_replay.py` -- `scheduled_jobs` + `audit_events` DDL
- `app/api/routes/schedules.py` -- schedule CRUD routes
- `app/api/routes/dead_letter.py` -- dead-letter job + webhook list/replay routes
- `app/models/schedule.py` -- `ScheduledJob` model
- `app/models/audit.py` -- `AuditEvent` model
- `app/schemas/schedule.py` -- schedule Pydantic schemas
- `app/schemas/audit.py` -- audit Pydantic schemas
- `app/services/schedule_service.py` -- `compute_next_run` only
- `app/services/audit_service.py` -- audit event writer
- `scripts/capstone5_demo_flow.sh` -- curl demo flow
- `tests/test_schedules.py`, `tests/test_dead_letter.py`, `tests/test_scheduler_service.py` -- new tests

**Modified source / test / config files (Capstone 5 deliverables; not modified in this docs pass):**

- `app/main.py` -- mounts `schedules_router` and `dead_letter_router`
- `app/models/__init__.py` -- registers `ScheduledJob` and `AuditEvent`
- `app/models/workspace.py` -- workspace relationships
- `app/scheduler/main.py` -- scheduler poll loop with duplicate-run prevention
- `app/services/transitions.py` -- `dead_letter -> pending` transition
- `tests/test_transitions.py`, `tests/test_worker.py` -- tests added
- `pyproject.toml`, `uv.lock` -- dependency resolution

**Docs changed in this lock-gate candidate pass:**

- `docs/implementation-logs/capstone-5/2026-06-07-capstone-5-lock.md` -- this file (new)
- `README.md` -- current-state line and milestones table row 5
- `docs/capstone_status.md` -- table row 5 and Capstone 5 lock-gate candidate section

**Docs from earlier Capstone 5 passes (inspected; preserved as historical gate records):**

- `docs/implementation-logs/capstone-5/2026-06-07-capstone-5-start.md`
- `docs/implementation-logs/capstone-5/2026-06-07-claude-code-core-build.md`
- `docs/implementation-logs/capstone-5/2026-06-07-claude-code-proof-work.md`
- `docs/implementation-logs/capstone-5/2026-06-07-pre-revision-role-summary.md`
- `docs/implementation-logs/capstone-5/2026-06-07-claude-code-revision-work.md`
- `docs/implementation-logs/capstone-5/2026-06-07-claude-code-portfolio-work.md`
- `docs/ReliableFlow_Build_Workflow.md` -- Capstone 5 section (inspected)

---

## Verifier Chain

| Pass | Verifier | Outcome | Notes |
|------|----------|---------|-------|
| Core Build | Hegel | FAIL | Defects identified; fix applied |
| Core Build | Newton | PASS | All checks passed |
| Proof Work | Kuhn | FAIL | Defects identified; fix applied |
| Proof Work | Copernicus | PASS | All checks passed |
| Pre-Revision Summary | Mendel | FAIL | Defects identified; fix applied |
| Pre-Revision Summary | Kepler | FAIL | Residual defects; fix applied |
| Pre-Revision Summary | Laplace | FAIL | Residual defects; fix applied |
| Pre-Revision Summary | Popper | FAIL | Max Claude fix loop reached; lead applied minimal docs correction |
| Pre-Revision Summary | Wegener | PASS | Summary accurate after lead correction |
| Revision Work | Feynman | FAIL | Defects identified; fix applied |
| Revision Work | Boyle | PASS | All checks passed |
| Portfolio Work | Aquinas | FAIL | Defects identified; fix iteration 1 applied |
| Portfolio Work | Erdos | FAIL | Residual defects; fix iteration 2 applied |
| Portfolio Work | Pauli | FAIL | Residual defects; fix iteration 3 applied |
| Portfolio Work | Socrates | PASS | All checks passed |
| Final independent lock-gate | Bernoulli | FAIL | Demo-script schedule display labels used `:id`; fix applied |
| Final independent lock-gate | Franklin | PASS | All command-gate checks passed; Capstone 5 locked |

---

## Lock-Gate Command Gate

The final independent verifier must run all of the following and confirm all PASS:

```bash
git diff --cached --check
git diff --check
make lint
make test
uv lock --check
uv run alembic heads
uv run alembic upgrade head --sql
uv run pytest tests/test_schedules.py tests/test_dead_letter.py tests/test_scheduler_service.py tests/test_transitions.py tests/test_worker.py -q
```

Expected outcomes:

| Command | Expected |
|---------|----------|
| `git diff --cached --check` | exit 0, no whitespace errors |
| `git diff --check` | exit 0, no whitespace errors |
| `make lint` | `All checks passed!` |
| `make test` | 171 passed |
| `uv lock --check` | lock file consistent (resolved 37 packages) |
| `uv run alembic heads` | single head `0004` |
| `uv run alembic upgrade head --sql` | offline DDL through migration `0004`, including `scheduled_jobs` and `audit_events` |
| `uv run pytest tests/test_schedules.py tests/test_dead_letter.py tests/test_scheduler_service.py tests/test_transitions.py tests/test_worker.py -q` | 77 passed |

---

## Command Results (this lock-gate candidate pass, 2026-06-07)

| Command | Result |
|---------|--------|
| `git diff --cached --check` | PASS -- exit 0 |
| `git diff --check` | PASS -- exit 0 |
| `make lint` | PASS -- `All checks passed!` |
| `make test` | PASS -- 171 passed in 0.91s |
| `uv lock --check` | PASS -- resolved 37 packages in 3ms |
| `uv run alembic heads` | PASS -- single head `0004` |
| `uv run alembic upgrade head --sql` | PASS -- offline SQL generated through migration `0004`, including `scheduled_jobs` and `audit_events` |
| `uv run pytest tests/test_schedules.py tests/test_dead_letter.py tests/test_scheduler_service.py tests/test_transitions.py tests/test_worker.py -q` | PASS -- 77 passed in 0.76s |
| stale-lock / stale-route `rg` scan | PASS -- matches are only Capstone 3/4 historical lock text, or Capstone 5 historical fix-note examples that immediately show the corrected routes |

---

## Successful Checks

- Full suite: 171 tests pass.
- Targeted 5-file subset: 77 tests pass.
- Lint clean (`All checks passed!`).
- Lock file consistent; 37 packages resolved.
- Alembic single head `0004`; offline DDL complete through `0004` including `scheduled_jobs` and
  `audit_events`.
- No whitespace errors in staged or unstaged diffs.
- Stale-lock / stale-route scan clean for current Capstone 5 docs (remaining matches are
  historical Capstone 3/4 lock text or fix-note examples that show corrected routes).
- No source, test, migration, schema, service, route, config, pyproject, or uv.lock files touched
  in this docs pass.

---

## Failed Checks

None in this pass.

---

## Caveats (Non-blocking)

- **LOCKED.** Capstone 5 is LOCKED as v0.6-scheduler-replay (2026-06-07). Final independent
  lock-gate passed (Franklin PASS). Lock commit boundary only; no git tag was created.
- **Mocked DB only.** All 171 tests use mocked/faked DB sessions and in-process ASGITransport;
  no live-DB or live-HTTP integration proof. Migration DDL verified offline only via
  `uv run alembic upgrade head --sql`.
- **No live demo run.** `scripts/capstone5_demo_flow.sh` provides the curl sequence; live
  execution requires `docker compose up`. A cosmetic inconsistency remains (direct curl
  assignments outside `run()` do not print a command line); `run()` calls are redacted correctly.
- **No async webhook dispatcher poller.** Replayed webhook deliveries return to `pending` but are
  not auto-dispatched; deferred to Capstone 6.
- **`actor_id=None` for replay audit events.** `require_workspace` yields `Workspace`, not
  `APIKey`; extracting the key UUID requires a new dependency. Deferred to Capstone 6.
- **Scheduler `IntegrityError` race path skips one tick window.** On race, rollback reverts the
  `next_run_at` update; the schedule is re-processed on the next tick. Safe, but no exactly-once
  guarantee.
- **No git tag.** `v0.6-scheduler-replay` is a documentation release-label target only; no
  `git tag` has been created and none is planned in this workflow. This project uses a lock commit
  boundary, not verified git tags.
- **Observability is Capstone 6.** request_id middleware, structured JSON logs, and the metrics
  endpoint are out of Capstone 5 scope.

---

## Known Risks

- The scheduler `IntegrityError` race path does not advance `next_run_at` on conflict (rollback
  reverts the update); the schedule is retried on the next tick. Under sustained contention this
  could repeatedly miss a tick window. Only proven correct under mocked conditions; live-DB
  concurrency behavior is unverified until Capstone 6.
- `FOR UPDATE SKIP LOCKED` live concurrency proof remains deferred to Capstone 6; all worker and
  scheduler tests use mocked async sessions.
- Migration `0004` DDL is verified offline only; constraint and index behavior against a running
  PostgreSQL instance is not confirmed.
- Dead-letter replay relies on the partial unique index plus an application-layer pre-check for
  duplicate prevention; there is no `INSERT ... ON CONFLICT` clause. No exactly-once guarantee.
- Any routes added in future capstones must add corresponding tenant-isolation and replay tests.

---

## Final Lock-Gate Result

Final independent lock-gate: Franklin PASS (2026-06-07). All command-gate checks passed.
Capstone 5 is LOCKED as v0.6-scheduler-replay. No git tag was created; v0.6-scheduler-replay
is a documentation release-label / lock commit boundary only.

The remaining project work moves to Capstone 6: observability, Docker/CI finalization, and
portfolio polish.

---

## Fix Iteration 1 (2026-06-07)

- **Finding:** Bernoulli -- FAIL. The proof demo script `scripts/capstone5_demo_flow.sh` used
  stale display labels `GET/PATCH/DELETE /api/v1/schedules/:id` in three `header` lines (2c, 2d,
  2f), which do not match the actual route path parameter `{schedule_id}` documented in this log
  and implemented in `app/api/routes/schedules.py`.
- **Correction (display/header text only):** Updated the three `header` strings to read
  `GET /api/v1/schedules/{schedule_id}`, `PATCH /api/v1/schedules/{schedule_id}`, and
  `DELETE /api/v1/schedules/{schedule_id}`. The curl request URLs (which use `${SCHED_ID}`) and the
  `SCHED_ID` variable were not changed.
- **Scope:** No runtime source, tests, migrations, schemas, services, routes, `pyproject.toml`,
  `uv.lock`, commits, or tags were touched. Only the demo-script header labels and this log entry.
- **Quick checks:** `git diff --check` clean; `rg` confirms the `:id` display labels are gone and
  the `{schedule_id}` labels are present.
- **Status after fix:** lock-gate documentation candidate; final independent lock-gate pending;
  Capstone 5 not locked until Franklin re-verification.

---

## Final Attribution Update (2026-06-07)

- **Final independent verifier:** Franklin -- PASS.
- **Result:** Capstone 5 LOCKED as v0.6-scheduler-replay.
- **No git tag:** `v0.6-scheduler-replay` is a documentation release-label / lock commit boundary only.
- **Docs updated:** `README.md`, `docs/capstone_status.md`, and this lock log now attribute the final
  lock to Franklin PASS.
