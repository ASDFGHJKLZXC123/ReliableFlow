# Capstone 5 Proof Work Log

**Date:** 2026-06-07
**Role:** Claude Code (implementer)
**Scope:** Capstone 5 Proof Work only -- no new feature code

---

## What was done

Produced concrete proof artifacts for Capstone 5 (scheduler + dead-letter replay):

1. Ran all standard verification commands and recorded exact outcomes.
2. Ran the 39 targeted Capstone 5 tests in isolation and recorded outcomes.
3. Created `scripts/capstone5_demo_flow.sh` -- a curl-based walkthrough of every
   Capstone 5 API surface. The script is deterministic and safe; it reads the API
   key from `RF_API_KEY` env var (no secrets committed).
4. Updated `docs/capstone_status.md` with a Capstone 5 Proof Work section and
   command results.

---

## Files changed

| File | Change |
|------|--------|
| `scripts/capstone5_demo_flow.sh` | New -- curl demo flow for all Capstone 5 endpoints |
| `docs/capstone_status.md` | Added Capstone 5 Proof Work section |
| `docs/implementation-logs/capstone-5/2026-06-07-claude-code-proof-work.md` | This file |

No source, test, migration, schema, or config files were changed.

---

## Verification commands run

| Command | Result |
|---------|--------|
| `git diff --check` | PASS -- exit 0 |
| `make lint` | PASS -- `All checks passed!` |
| `make test` | PASS -- 171 passed |
| `uv lock --check` | PASS -- lock file consistent |
| `uv run alembic heads` | PASS -- single head `0004` |
| `uv run alembic upgrade head --sql` | PASS -- DDL for `scheduled_jobs` and `audit_events` printed |
| `uv run pytest tests/test_schedules.py tests/test_dead_letter.py tests/test_scheduler_service.py -v` | PASS -- 39 passed |

---

## Targeted proof test results (39 tests)

### test_schedules.py (13 tests)

| Test | Result |
|------|--------|
| test_create_schedule_returns_201 | PASS |
| test_create_schedule_invalid_cron_returns_422 | PASS |
| test_create_schedule_missing_cron_returns_422 | PASS |
| test_list_schedules_empty | PASS |
| test_list_schedules_returns_items | PASS |
| test_get_schedule_returns_detail | PASS |
| test_get_schedule_not_found_returns_404 | PASS |
| test_get_schedule_cross_tenant_returns_404 | PASS |
| test_patch_schedule_updates_name | PASS |
| test_patch_schedule_invalid_cron_returns_422 | PASS |
| test_patch_schedule_not_found_returns_404 | PASS |
| test_delete_schedule_returns_204 | PASS |
| test_delete_schedule_not_found_returns_404 | PASS |

### test_dead_letter.py (14 tests)

| Test | Result |
|------|--------|
| test_list_dead_letter_jobs_empty | PASS |
| test_list_dead_letter_jobs_returns_items | PASS |
| test_replay_dead_letter_job_returns_pending | PASS |
| test_replay_dead_letter_job_writes_audit_event | PASS |
| test_replay_dead_letter_job_not_found_returns_404 | PASS |
| test_replay_dead_letter_job_cross_tenant_returns_404 | PASS |
| test_replay_non_dead_letter_job_returns_409 | PASS |
| test_list_dead_letter_webhooks_empty | PASS |
| test_list_dead_letter_webhooks_returns_items | PASS |
| test_replay_dead_letter_webhook_resets_to_pending | PASS |
| test_replay_dead_letter_webhook_writes_audit_event | PASS |
| test_replay_dead_letter_webhook_not_found_returns_404 | PASS |
| test_replay_dead_letter_webhook_cross_tenant_returns_404 | PASS |
| test_replay_non_dead_letter_webhook_returns_409 | PASS |

### test_scheduler_service.py (12 tests)

| Test | Result |
|------|--------|
| TestComputeNextRun::test_daily_9am_advances_one_day | PASS |
| TestComputeNextRun::test_result_is_timezone_aware | PASS |
| TestComputeNextRun::test_every_minute_advances_one_minute | PASS |
| TestComputeNextRun::test_same_base_always_gives_same_result | PASS |
| TestProcessOneSchedule::test_creates_job_for_due_schedule | PASS |
| TestProcessOneSchedule::test_job_has_correct_idempotency_key | PASS |
| TestProcessOneSchedule::test_audit_event_written_with_system_actor | PASS |
| TestProcessOneSchedule::test_next_run_at_advances_from_scheduled_time_not_now | PASS |
| TestProcessOneSchedule::test_last_run_at_set_to_scheduled_time | PASS |
| TestProcessOneSchedule::test_duplicate_pre_check_skips_job_creation | PASS |
| TestProcessOneSchedule::test_integrity_error_returns_false_without_exception | PASS |
| TestProcessOneSchedule::test_no_drift_invariant | PASS |

---

## Demo flow script

`scripts/capstone5_demo_flow.sh` covers:

1. Health checks (`/health/live`, `/health/ready`)
2. Schedule CRUD -- POST, GET list, GET detail, PATCH (disable + rename), DELETE
3. Scheduler idempotency key format proof (documented inline with test references)
4. Dead-letter job replay -- documented curl sequence + audit event description
5. Dead-letter webhook replay -- documented curl sequence + audit event description
6. `audit_events` DDL excerpt from offline `alembic upgrade head --sql`

Sections that require a running database (steps 2, 4, 5) are executable against a
live stack via `docker compose up`. Steps 3 and 6 are self-contained documentation.
Steps 4 and 5 include database seed prerequisites in comments.

Usage:
```
export RF_API_KEY=<raw key from scripts/seed.py>
export RF_BASE_URL=http://localhost:8000
bash scripts/capstone5_demo_flow.sh
```

---

## Successful checks

- `make lint` -- ruff passes with no issues
- `make test` -- 171 tests pass (130 baseline + 39 targeted new route/service tests + 2 added to existing transition/worker files = 171)
- `uv lock --check` -- lock file is consistent with pyproject.toml
- `uv run alembic heads` -- single head `0004`; no branch
- `uv run alembic upgrade head --sql` -- DDL for `scheduled_jobs` and `audit_events`
  printed cleanly; migration chain `0003 -> 0004` confirmed
- Targeted 39-test run -- all pass in 0.56s

---

## Failed checks

None.

---

## Known risks / caveats (non-blocking, inherited from Core Build)

- **Mocked tests only.** All 171 tests use mocked/in-process sessions. No live-DB
  proof; migration DDL verified offline only.
- **No live HTTP proof.** Dead-letter and schedule endpoints not exercised against a
  running server in this pass. The demo script provides the curl commands; they require
  `docker compose up` to execute.
- **No async webhook dispatcher poller.** Replayed webhook deliveries return to
  `pending` status but are not auto-dispatched; dispatcher wiring is deferred.
- **No exactly-once guarantee.** The scheduler's pre-check + `IntegrityError` catch
  provides best-effort idempotency; exactly-once requires distributed locking.
- **actor_id=None for replay audit events.** `require_workspace` yields a `Workspace`
  object, not an `APIKey`; extracting the key UUID would require a new dependency.
  Deferred to Capstone 6.
- **Scheduler IntegrityError race path.** If the IntegrityError branch fires (concurrent
  scheduler instances), `schedule.next_run_at` is NOT advanced in that branch (rollback
  reverts it). The schedule will be re-processed on the next tick. This is safe but
  means one missed tick window on the race.

---

## Fix Iteration 1 (2026-06-07) — Kuhn findings addressed

Verifier Kuhn reported three issues:

1. **High — shell script piping bug.** `run()` used `eval "$@"` and printed command text
   to stdout; piped calls like `run curl ... | jq` sent the echo text into jq, aborting
   under `set -o pipefail`. **Fix:** `run()` now prints redacted command to stderr and
   executes via `"$@"` (no eval). Piped consumers receive only real curl output.

2. **Medium — dead-letter test count overstated.** Proof log stated 16 tests with a
   "(2 additional list tests)" placeholder; actual `tests/test_dead_letter.py` has 14
   named tests. **Fix:** Section header updated to "(14 tests)", placeholder row removed,
   breakdown corrected to 13 + 14 + 12 = 39 targeted tests.

3. **Low — API key printed in plain text.** `run()` echoed `$*` which included the
   `X-Api-Key` header value. **Fix:** sed substitution masks `${KEY}` as `***REDACTED***`
   before printing; the live key never appears in script stdout/stderr.

No source, test, migration, or config files were changed in this iteration.

---

## Final status

**PASS** -- Proof Work complete. No source code modified. 39 targeted tests pass.
Demo flow script syntax-validated and pipefail-safe.
