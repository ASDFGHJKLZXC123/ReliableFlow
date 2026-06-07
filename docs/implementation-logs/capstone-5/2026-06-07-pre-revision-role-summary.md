# Capstone 5 Pre-Revision Role Summary

**Date:** 2026-06-07
**Pass type:** Pre-Revision summary (docs only -- no source, tests, migrations, pyproject, or lockfile)
**Status (current):** Pre-Revision Summary PASS (Wegener) -- Revision Work PASS (Boyle) -- Portfolio Work PASS (Socrates) -- final independent lock-gate PASS (Franklin) -- LOCKED v0.6-scheduler-replay
**Status (historical at time of writing):** Pending pre-revision re-verification -- Revision Work not started -- not locked

---

## Pre-Revision Summary Fix Iteration 3 (2026-06-07)

**Verifier:** Laplace -- FAIL

**Findings addressed in this iteration (docs only -- no source changed):**

1. **Medium -- README.md stale dead-letter route wording.** Line 5 still listed
   `GET/POST /api/v1/dead-letter/jobs/{id}/replay` and `GET/POST /api/v1/dead-letter/webhooks/{id}/replay`.
   Replaced with the four exact routes: `GET /api/v1/dead-letter/jobs`,
   `POST /api/v1/dead-letter/jobs/{job_id}/replay`, `GET /api/v1/dead-letter/webhooks`,
   `POST /api/v1/dead-letter/webhooks/{delivery_id}/replay`.

2. **Medium -- docs/capstone_status.md Pre-Revision Summary status stale.** Proof Work Notes
   line and Capstone 5 status row omitted Kepler FAIL and fix iteration 2. Updated both to
   record: Mendel FAIL -- fix iteration 1 applied -- Kepler FAIL -- fix iteration 2 applied
   -- Laplace FAIL -- fix iteration 3 applied -- pending re-verification.

**Status:** Pending re-verification. Not claiming PASS.

**Files changed in this fix iteration:** `README.md`, `docs/capstone_status.md`, and this file.

---

## Pre-Revision Summary Fix Iteration 2 (2026-06-07)

**Verifier:** Kepler -- FAIL

**Findings addressed in this iteration (docs only -- no source changed):**

1. **Medium -- capstone_status.md Capstone 5 status row stale.** Row still said "Mendel FAIL
   -- fix iteration 1 in progress." Updated to: Mendel FAIL -- fix iteration 1 applied --
   Kepler FAIL -- fix iteration 2 applied -- pending re-verification.

2. **Low -- demo script top comment false.** Comment claimed "Each section prints the curl
   command." Corrected to: "run() calls print redacted commands to stderr; direct curl
   assignments do not print command text."

3. **Low -- README milestones table imprecise dead-letter routes.** Row 5 said
   `GET/POST .../{id}/replay`. Replaced with exact routes: GET /api/v1/dead-letter/jobs,
   POST /api/v1/dead-letter/jobs/{job_id}/replay, GET /api/v1/dead-letter/webhooks,
   POST /api/v1/dead-letter/webhooks/{delivery_id}/replay.

4. **Status wording.** Updated Current Status to reflect Kepler FAIL -> fix iteration 2
   applied, pending re-verification. Not marking as PASS.

**Files changed in this fix iteration:** `docs/capstone_status.md`, `README.md`,
`scripts/capstone5_demo_flow.sh`, and this file.

---

## Pre-Revision Summary Fix Iteration 1 (2026-06-07)

**Verifier:** Mendel -- FAIL

**Findings addressed in this iteration (docs only -- no source changed):**

1. **Medium -- schedule_service.py misrepresented.** The Services section falsely stated
   that `app/services/schedule_service.py` contained schedule CRUD helpers. Actual content:
   only `compute_next_run` (a pure helper function). Schedule CRUD is in
   `app/api/routes/schedules.py`. Corrected.

2. **Low -- dead-letter route list imprecise.** The Routes section described routes as
   `GET/POST /api/v1/dead-letter/jobs` and `GET/POST /api/v1/dead-letter/webhooks/{id}/replay`.
   Actual routes: `GET /api/v1/dead-letter/jobs`, `POST /api/v1/dead-letter/jobs/{job_id}/replay`,
   `GET /api/v1/dead-letter/webhooks`, `POST /api/v1/dead-letter/webhooks/{delivery_id}/replay`.
   Corrected to list all four routes explicitly.

3. **Low -- transitions test count.** Changed "2 tests added in test_transitions.py" to
   1 test in `tests/test_transitions.py` and 1 test in `tests/test_worker.py`.

4. **Low -- demo script caveat wording.** Clarified that direct curl calls do not print
   command text to stdout; the inconsistency is that some calls do not print at all, not
   that secrets are printed.

5. **Status wording.** Updated Current Status to reflect Mendel FAIL -> fix iteration 1
   applied, pending re-verification. Not marking as PASS.

**Files changed in this fix iteration:** this file only.

---

## Purpose

This log records what each role/workstream completed in Capstone 5 before Revision Work begins.
It is the required pre-condition gate: Revision Work must not start until this log exists.

---

## Role Summaries

### 1. Pre-Build / Scope Reconciliation

**Who:** Orchestrator + Claude Code (docs pass)

**What was done:**

The README milestones table and `docs/capstone_status.md` each described Capstone 5 as
"Observability, structured logs, metrics endpoint, audit events, debugging writeups."
Both primary planning documents (`docs/ReliableFlow_Build_Workflow.md` and
`ReliableFlow_Building_Plan.md`) agreed on a different scope: Scheduler + Dead-Letter Replay.

Reconciliation outcome (adopted):

- Capstone 5 scope: scheduled_jobs model/table, schedule CRUD API, scheduler poll loop,
  duplicate prevention (idempotency key = schedule_id + ':' + scheduled_run_time),
  dead-letter job replay endpoint, dead-letter webhook replay endpoint, audit_events table
  for replay and scheduler-create actions.
- Capstone 6 scope (moved from stale descriptions): request_id middleware, structured JSON
  logs, GET /api/v1/metrics/summary, debugging writeups, Docker Compose finalization,
  GitHub Actions CI, README badges, architecture diagram, portfolio polish.

A start log was created:
`docs/implementation-logs/capstone-5/2026-06-07-capstone-5-start.md`

README and `docs/capstone_status.md` rows 5 and 6 were updated to match.

No source, test, migration, schema, service, route, config, pyproject, or lock files were touched.

---

### 2. Core Build -- Claude Code (implementer)

**Who:** Claude Code

**What was implemented:**

**Models and migration:**

- `app/models/schedule.py` -- `ScheduledJob` ORM model (id, workspace_id, name, job_type,
  cron_expression, payload_template_json, is_active, last_run_at, next_run_at, created_at,
  updated_at; index `idx_scheduled_jobs_due` on `(is_active, next_run_at)`).
- `app/models/audit.py` -- `AuditEvent` ORM model (id, workspace_id, actor_type, actor_id,
  event_type, entity_type, entity_id, metadata_json, created_at).
- `app/models/__init__.py` -- registered both new models.
- `alembic/versions/0004_capstone5_scheduler_replay.py` -- migration chained from 0003;
  creates `scheduled_jobs` and `audit_events` tables with all columns and indexes.

**Schemas:**

- `app/schemas/schedule.py` -- `ScheduleCreate`, `ScheduleRead`, `ScheduleUpdate` (Pydantic v2;
  croniter.is_valid() validator on cron_expression returns 422 on malformed expression).
- `app/schemas/audit.py` -- `AuditEventRead` schema.

**Services:**

- `app/services/schedule_service.py` -- `compute_next_run` helper only (pure function;
  takes cron expression and a base datetime, returns next UTC datetime via croniter).
  Schedule CRUD (create, list, get, update, delete) is implemented directly in
  `app/api/routes/schedules.py`, not in this service file.
- `app/services/audit_service.py` -- `create_audit_event` helper (writes one row per call;
  used by replay routes and scheduler).

**Routes:**

- `app/api/routes/schedules.py` -- POST/GET/GET-detail/PATCH/DELETE `/api/v1/schedules`;
  all require X-Api-Key auth; all filter by workspace_id.
- `app/api/routes/dead_letter.py` -- four routes, all workspace-scoped:
  - `GET  /api/v1/dead-letter/jobs` -- list dead-letter jobs
  - `POST /api/v1/dead-letter/jobs/{job_id}/replay` -- replay one dead-letter job
  - `GET  /api/v1/dead-letter/webhooks` -- list dead-letter webhook deliveries
  - `POST /api/v1/dead-letter/webhooks/{delivery_id}/replay` -- replay one dead-letter webhook

**Scheduler service:**

- `app/scheduler/main.py` -- async poll loop: finds due schedules, creates Jobs with
  idempotency_key = `schedule_id:scheduled_run_time`, advances `next_run_at` from
  scheduled_run_time (not now()) to prevent drift, writes audit_event on each scheduler-create
  action, handles IntegrityError (duplicate idempotency key on race), SIGTERM/SIGINT graceful
  shutdown.

**Transitions update:**

- `app/services/transitions.py` -- added `dead_letter -> pending` to VALID_TRANSITIONS
  (required for replay; was not present at Capstone 4 lock).

**Tests:**

- `tests/test_schedules.py` -- 13 new tests covering schedule CRUD and workspace isolation.
- `tests/test_dead_letter.py` -- 14 new tests covering dead-letter list and replay for both
  jobs and webhook deliveries, including audit event writes and 409 on non-dead-letter status.
- `tests/test_scheduler_service.py` -- 12 new tests covering `compute_next_run`, due-schedule
  processing, idempotency key format, audit event written with system actor, next_run_at
  computed from scheduled_run_time, IntegrityError path returns false without exception.
- `tests/test_transitions.py` -- 1 test added for the new `dead_letter -> pending` transition.
- `tests/test_worker.py` -- 1 test added to cover worker interaction with the new transition.
- Total test count after Core Build: 171 (130 baseline + 41 net new).

**Documentation:**

- `README.md` -- milestones table rows 5 and 6 updated.
- `docs/capstone_status.md` -- Capstone 5 Core Build section added.

**Core Build decisions recorded:**

- `dead_letter -> pending` added to VALID_TRANSITIONS; pre-build assumption it was already
  present was incorrect.
- Webhook replay resets attempt_count to 0 (full retry budget; continuing from exhausted
  count would risk immediate re-dead-lettering).
- next_run_at computed from scheduled_run_time (not now()) to prevent drift; invariant tested.
- actor_id=None for replay audit events (`require_workspace` yields `Workspace`, not `APIKey`;
  extracting key UUID needs a new dependency -- deferred to Capstone 6).

**Core Build command results:**

| Command | Result |
|---------|--------|
| `git diff --check` | PASS -- exit 0 |
| `make lint` | PASS -- All checks passed! |
| `make test` | PASS -- 171 passed |
| `uv lock --check` | PASS |
| `uv run alembic heads` | PASS -- single head `0004` |
| `uv run alembic upgrade head --sql` | PASS -- DDL for scheduled_jobs and audit_events |
| import checks | PASS -- ScheduledJob, AuditEvent, schedule router, dead-letter router, scheduler service |

**Implementation log:** `docs/implementation-logs/capstone-5/2026-06-07-claude-code-core-build.md`

---

### 3. Core Build -- Independent Verification

**Who:** Hegel (first verifier), Newton (second verifier); Claude Code (docs fix iteration 1)

**Hegel outcome: FAIL**

Hegel identified docs-only issues (non-blocking for source correctness):
- Implementation log file missing from expected path or had structural gaps.
- capstone_status.md section wording not fully aligned with actual deliverables.

No source, test, migration, or config defects were reported.

**Claude Code docs fix iteration 1:**

Addressed Hegel's findings: updated/completed the Core Build implementation log and
capstone_status.md wording. No source, test, migration, or config files changed.

**Newton outcome: PASS**

Newton confirmed all standard verification commands passed:
- `make lint` PASS
- `make test` PASS -- 171 passed
- `uv lock --check` PASS
- `uv run alembic heads` PASS -- single head `0004`
- `uv run alembic upgrade head --sql` PASS -- DDL for scheduled_jobs and audit_events
- import checks PASS

Newton noted the same non-blocking caveats carried from Core Build (no live-DB proof,
mocked tests only, no live HTTP proof, actor_id=None). Accepted as known and deferred.

---

### 4. Proof Work -- Claude Code (implementer)

**Who:** Claude Code

**What was done:**

1. Ran all standard verification commands and recorded exact outcomes.
2. Ran the 39 targeted Capstone 5 tests in isolation with -v and recorded per-test results.
3. Created `scripts/capstone5_demo_flow.sh` -- a curl-based walkthrough of every Capstone 5
   API surface (health checks, schedule CRUD, scheduler idempotency key format documentation,
   dead-letter job replay, dead-letter webhook replay, audit_events DDL excerpt). Reads
   `RF_API_KEY` from env; no secrets committed. Requires `docker compose up` for live sections.
4. Updated `docs/capstone_status.md` with Proof Work section and command results.

**Proof Work command results:**

| Command | Result |
|---------|--------|
| `git diff --check` | PASS -- exit 0 |
| `make lint` | PASS -- All checks passed! |
| `make test` | PASS -- 171 passed |
| `uv lock --check` | PASS |
| `uv run alembic heads` | PASS -- single head `0004` |
| `uv run alembic upgrade head --sql` | PASS -- DDL for scheduled_jobs and audit_events |
| `uv run pytest tests/test_schedules.py tests/test_dead_letter.py tests/test_scheduler_service.py -v` | PASS -- 39 passed |

**Implementation log:** `docs/implementation-logs/capstone-5/2026-06-07-claude-code-proof-work.md`

---

### 5. Proof Work -- Independent Verification

**Who:** Kuhn (first verifier), Copernicus (second verifier); Claude Code (fix iteration 1)

**Kuhn outcome: FAIL**

Kuhn identified three issues in `scripts/capstone5_demo_flow.sh`:

1. **High -- shell script piping bug.** `run()` used `eval "$@"` and printed command text
   to stdout; piped calls like `run curl ... | jq` sent the echo text into jq, aborting
   under `set -o pipefail`.
2. **Medium -- dead-letter test count overstated.** Proof log stated 16 dead-letter tests
   with a "(2 additional list tests)" placeholder; actual file has 14 named tests.
3. **Low -- API key printed in plain text.** `run()` echoed `$*` which included the
   `X-Api-Key` header value.

**Claude Code fix iteration 1:**

- `run()` now prints redacted command to stderr and executes via `"$@"` (no eval). Piped
  consumers receive only real curl output.
- Proof log dead-letter test count corrected to 14; breakdown updated to 13 + 14 + 12 = 39.
- sed substitution masks `${KEY}` as `***REDACTED***` before printing; live key never appears
  in script stdout/stderr.

No source, test, migration, or config files were changed in this iteration.

**Copernicus outcome: PASS**

Copernicus confirmed:
- `bash -n scripts/capstone5_demo_flow.sh` PASS -- syntax valid, no parse errors.
- `set -o pipefail` safe -- `run()` no longer injects echo output into piped consumers.
- Key redaction confirmed -- `***REDACTED***` substitution present.
- Test counts consistent -- 39 total (13 + 14 + 12).
- All standard commands (lint, test, alembic heads, alembic sql, lock check) PASS.

Copernicus noted non-blocking caveats (accepted, not blocking):
- No live-DB proof; all tests mocked.
- No live HTTP demo run in this pass.
- No async webhook dispatcher poller wired.
- Scheduler IntegrityError race path may skip one tick window.
- actor_id=None for replay audit events.
- Not every curl call in the demo script prints a redacted command line before executing.
  Piped calls are handled via the `run()` function (prints redacted command to stderr, executes
  via "$@"). Direct `curl ... | jq` expressions outside `run()` do not print a command line;
  this is cosmetically inconsistent but not a security or pipefail issue.

---

### 6. Orchestrator Role

**Who:** Lead/Integrator (Orchestrator)

**What was done:**

- Identified scope conflict between stale README/capstone_status descriptions and
  authoritative planning documents; directed Claude Code to perform scope reconciliation
  before any source work began.
- Kept the workflow moving through the verification chain: Core Build -> Hegel (FAIL) ->
  Claude fix -> Newton (PASS) -> Proof Work -> Kuhn (FAIL) -> Claude fix -> Copernicus (PASS).
- Routed all implementation and fix work exclusively through Claude Code (implementer role).
- Commissioned independent sub-agent verifiers (Hegel, Newton, Kuhn, Copernicus) at each
  required gate; did not advance to the next pass until an independent PASS was obtained.
- Confirmed that Proof Work independent verification PASS (Copernicus) is achieved before
  authorizing the Pre-Revision Summary pass.
- Is directing this Pre-Revision Summary log to be created before Revision Work begins.

---

## Current Status

**Pending pre-revision re-verification. Revision Work not started. Not locked.**

- Core Build: complete. Independent verification: Newton PASS.
- Proof Work: complete. Independent verification: Copernicus PASS.
- Pre-Revision Summary: this document -- Mendel FAIL; Claude Code fix iteration 1 applied
  (2026-06-07); Kepler FAIL; Claude Code fix iteration 2 applied (2026-06-07); Laplace FAIL;
  Claude Code fix iteration 3 applied (2026-06-07); pending re-verification. Not yet PASS.
- Revision Work: not started.
- Portfolio Work: not started.
- Lock gate: not started.

*(The above block is the historical status at the time of pre-revision fix iteration 3.
See addendum below for current status.)*

---

## Current Status Addendum (2026-06-07 -- post-Wegener, post-Revision Work)

*(SUPERSEDED -- historical snapshot at the time Revision Work was pending re-verification.
See the latest addendum below for current status.)*

- Core Build: complete -- independent verification PASS (Newton).
- Proof Work: complete -- independent verification PASS (Copernicus).
- Pre-Revision Summary: PASS (Wegener) -- verifier chain: Mendel FAIL, fix 1; Kepler FAIL,
  fix 2; Laplace FAIL, fix 3; Wegener PASS.
- Revision Work: complete -- pending independent verification (Feynman FAIL; Fix Iteration 1
  applied 2026-06-07; pending re-verification). NOT locked.
- Portfolio Work: not started.
- Lock gate: not started.

---

## Current Status Addendum (2026-06-07 -- post-Boyle PASS, post-Portfolio Work)

This is the latest current status; it supersedes the addendum above.

- Core Build: complete -- independent verification PASS (Newton).
- Proof Work: complete -- independent verification PASS (Copernicus).
- Pre-Revision Summary: PASS (Wegener) -- verifier chain: Mendel FAIL, fix 1; Kepler FAIL,
  fix 2; Laplace FAIL, fix 3; Wegener PASS.
- Revision Work: complete -- independent verification PASS (Boyle) -- verifier chain:
  Feynman FAIL, Fix Iteration 1 applied 2026-06-07, Boyle PASS.
- Portfolio Work: complete -- pending independent verification (Aquinas FAIL; Fix Iteration 1
  applied 2026-06-07; pending re-verification). NOT locked.
- Lock gate: not started.

---

## Current Status Addendum (2026-06-07 -- post-Franklin PASS)

- Core Build: PASS (Newton).
- Proof Work: PASS (Copernicus).
- Pre-Revision Summary: PASS (Wegener).
- Revision Work: PASS (Boyle).
- Portfolio Work: PASS (Socrates).
- Final independent lock-gate: PASS (Franklin).
- Capstone 5: LOCKED as v0.6-scheduler-replay. No git tag.

---

## Revision Work Input Classification

The following known items are classified to guide the Revision Work scope.
Be conservative: err toward "can fix later" over "must fix now."

### Must fix now

None identified. All functional gates have passed (Newton PASS, Copernicus PASS).
No correctness or safety defects are known in source, tests, or migration.

### Can fix later (known, non-blocking, deferred to Revision Work or future capstone)

- **No live-DB proof.** All 171 tests use mocked sessions. Migration DDL verified offline
  only. Live-DB proof deferred to Capstone 6.
- **No live HTTP demo run.** `scripts/capstone5_demo_flow.sh` syntax-validated but not
  executed against a running stack. Live execution requires `docker compose up`. Deferred
  to Capstone 6 or portfolio pass.
- **No async webhook dispatcher poller.** Replayed webhook deliveries return to `pending`
  but are not auto-dispatched. Deferred to Capstone 6 or later.
- **Scheduler IntegrityError race path skips one tick window.** If the IntegrityError branch
  fires (concurrent scheduler instances), `schedule.next_run_at` is not advanced in that
  branch (rollback reverts it). The schedule is re-processed on the next tick. Safe but
  one missed tick window on race. May be documented more prominently, or left as-is.
- **actor_id=None for replay audit events.** `require_workspace` yields `Workspace`, not
  `APIKey`; extracting the key UUID would require a new dependency. Accepted and deferred
  to Capstone 6.
- **Demo script command printing is inconsistent.** Direct `curl | jq` expressions outside
  `run()` do not print a command line; `run()` calls print to stderr. No command text is sent
  to stdout; this is a cosmetic inconsistency only. Can be polished in Portfolio Work.

### Cut from scope

Nothing is being cut from what was already delivered. All Capstone 5 scoped items are
implemented and verified.

### Move to future version / capstone

The following were deferred out of Capstone 5 at Pre-Build and remain out of scope:

- request_id middleware -> Capstone 6
- Structured JSON log format -> Capstone 6
- GET /api/v1/metrics/summary -> Capstone 6
- Debugging writeup docs -> Capstone 6
- Docker Compose finalization (all services wired) -> Capstone 6
- GitHub Actions CI -> Capstone 6
- Live-DB concurrency proof (FOR UPDATE SKIP LOCKED) -> Capstone 6
- Bearer alias for X-Api-Key -> future capstone if chosen
- rate-limit middleware -> Capstone 6 or later
- actor_id population for replay audit events -> Capstone 6
- Async webhook dispatcher poller -> Capstone 6 or later
- Exactly-once scheduler guarantee (distributed locking) -> future capstone if chosen

---

## Files Changed in This Pass

```
docs/implementation-logs/capstone-5/2026-06-07-pre-revision-role-summary.md  -- created (this file)
docs/capstone_status.md  -- Capstone 5 row and section updated (Proof Work verification PASS noted)
```

No source, test, migration, schema, service, route, config, pyproject, or uv.lock files were touched.
