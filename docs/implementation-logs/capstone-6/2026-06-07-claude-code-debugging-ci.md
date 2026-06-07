# Capstone 6 Debugging Docs and CI Completion -- Implementation Log

**Date:** 2026-06-07
**Author:** Claude Code
**Task:** Replace placeholder debugging docs with real writeups, add ruff format --check to CI,
add .coverage to .gitignore, correct the observability log, and document this pass.

## What was done

1. **GitHub Actions CI -- format check step added**
   Added `ruff format --check .` as a separate CI step after the existing Lint step in the `test`
   job of `.github/workflows/ci.yml`.

2. **Makefile -- format-check target added**
   Added `format-check` phony target (`uv run ruff format --check .`) alongside the existing
   `format` target so developers can run the same check locally.

3. **.gitignore -- .coverage added**
   `make coverage` writes a `.coverage` binary file locally. Added `.coverage` to `.gitignore`
   so it is not accidentally staged.

4. **Debugging docs -- placeholder files replaced**
   Removed three underscore-named placeholder files:
   - `docs/debugging/duplicate_webhook_delivery.md`
   - `docs/debugging/stuck_job_recovery.md`
   - `docs/debugging/tenant_isolation_bug.md`

   Created three hyphenated real writeups matching the names used in `ReliableFlow_Build_Workflow.md`:
   - `docs/debugging/duplicate-webhook-delivery.md`
   - `docs/debugging/stuck-running-job.md`
   - `docs/debugging/tenant-isolation-bug.md`

   Each file contains: **Symptom**, **Root cause**, **Fix**, **Test added**, **Lesson learned**.

   A subsequent documentation-only correction pass (no code changes) fixed inaccuracies
   introduced in the initial writeup:
   - `duplicate-webhook-delivery.md`: corrected header name to `X-ReliableFlow-Delivery-Id`
     (the actual header in `webhook_delivery_service.py`); rewrote root cause to accurately
     describe at-least-once semantics rather than implying the header was absent.
   - `stuck-running-job.md`: corrected recovery location to `app/services/worker.py`
     `recover_stuck_jobs`; replaced fabricated references to `started_at`,
     `JOB_LOCK_TIMEOUT_SECONDS`, advisory locks, and heartbeat tables with the actual
     predicate (`status=running AND locked_until < now`).
   - `tenant-isolation-bug.md`: replaced invented cached-query root cause with the real
     pattern (`require_workspace` dependency + `workspace_id` filter); corrected test
     references to name the files that actually contain cross-tenant assertions.

5. **Reference updates**
   Updated `docs/capstone_status.md` row 6 to use hyphenated filenames and mark Capstone 6
   as "In Progress" (was "Planned").

6. **Observability log corrected**
   Rewrote `docs/implementation-logs/capstone-6/2026-06-07-claude-code-observability.md` to
   document the production changes (`app/core/logging.py`, `app/core/request_context.py`,
   `app/api/routes/metrics.py`, `app/main.py` wiring) in addition to the tests.

## Files changed

- `.github/workflows/ci.yml` -- added Format check step
- `Makefile` -- added `format-check` target and phony declaration
- `.gitignore` -- added `.coverage`
- `docs/debugging/duplicate-webhook-delivery.md` -- new (replaced placeholder)
- `docs/debugging/stuck-running-job.md` -- new (replaced placeholder)
- `docs/debugging/tenant-isolation-bug.md` -- new (replaced placeholder)
- `docs/debugging/duplicate_webhook_delivery.md` -- deleted
- `docs/debugging/stuck_job_recovery.md` -- deleted
- `docs/debugging/tenant_isolation_bug.md` -- deleted
- `docs/capstone_status.md` -- updated row 6 filenames and status
- `docs/implementation-logs/capstone-6/2026-06-07-claude-code-observability.md` -- corrected

## Verification commands run

```
git diff --check
make lint
uv run ruff format --check .
```

## Successful checks

- `git diff --check`: no whitespace errors in modified files
- `make lint` (`uv run ruff check .`): all checks passed
- `uv run ruff format --check .`: no formatting issues (all files already compliant)

## Failed checks

None.

## Known risks

- Placeholder debugging files (underscore names) are deleted; any link in external notes pointing
  to the old filenames will 404. `docs/ReliableFlow_Build_Workflow.md` already used the hyphenated
  names so no reference update was needed there.
- The observability log correction is a rewrite of a previous log entry; the previous version
  understated scope by omitting production file changes.

## Final status

COMPLETE -- CI format-check step added, .coverage gitignored, real debugging docs written,
observability log corrected, all lint and format checks pass.
