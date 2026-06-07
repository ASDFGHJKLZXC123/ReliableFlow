# Capstone 2 — Revision Work Implementation Log

**Date:** 2026-06-06  
**Role:** Claude Code — Revision Work implementer  
**Starting state:** Core Build verified (Dewey PASS), Proof Work verified (Goodall PASS), 80 tests, lint clean.

---

## What was done

Examined all six revision candidates from the pre-revision role summary. Made minimal fixes for three; explicitly deferred three.

---

## Decisions by revision candidate

### 1. Live DB row-lock proof / fake DB tests

**Decision: Defer to Capstone 6.**

`FOR UPDATE SKIP LOCKED` is present in `claim_next_job` and `recover_stuck_jobs` but is only exercised via `AsyncMock` fake sessions. A live-PostgreSQL integration test would require Docker/CI infrastructure that is out of scope for Capstone 2.

The deferral is already documented in `docs/capstone_status.md` (known caveats), `docs/architecture.md` (Future Boundaries), and `docs/api_examples.md` (Capstone 2 Note). No new documentation needed.

No code or doc change made for this item.

### 2. Recovery attempt budget

**Decision: Intentional — add clarifying code comment.**

`recover_stuck_jobs` resets `status=running → pending` without incrementing `attempt_count`. This is the correct behavior: recovery is a liveness reset (e.g., worker died mid-job), not a new dispatch attempt. Charging the retry budget on recovery would unfairly penalize jobs that were never actually attempted.

**Fix:** Added a two-line comment inside the `for job in jobs:` loop in `app/services/worker.py` explaining that `attempt_count` is intentionally not incremented.

### 3. No-op handlers

**Decision: Add stub comments to both handlers.**

`_handle_email_mock_send` and `_handle_report_generate` were bare `pass` bodies with no indication of intent. Added a one-line comment to each (`# stub — real ... dispatch is deferred to a future capstone`) so future readers do not mistake them for complete implementations.

**Fix:** Two one-line comments added to `app/services/worker.py`.

### 4. `job_status.py` compatibility wrapper

**Decision: Keep. No change needed.**

The module header already states "Compatibility re-export. Canonical transition policy lives in `app/services/transitions.py`." There are no production callers, but removal would be churn with no benefit at this point. It is cheap to keep and provides a stable import path for any future callers. Deferred to a later capstone where removal can be bundled with a deliberate cleanup pass.

No code change made.

### 5. Docs overclaim — architecture.md Redis line

**Decision: Fix the stale "deferred to Capstone 2" phrasing.**

`docs/architecture.md` contained: "Redis 7 — ... Used in health check; job queue signaling deferred to Capstone 2."  Capstone 2 is now complete and Redis queue signaling was not implemented. The line falsely implied the feature had landed.

**Fix:** Updated the line to: "... job queue signaling (e.g., Redis-based wake-up) is not yet implemented and deferred to a future capstone."

### 6. Remaining docs overclaim scan (README.md, api_examples.md, capstone_status.md)

**Findings (original pass):** No live-concurrency overclaims found.

- `README.md` correctly states "Core Build verified, not yet locked" and makes no claim of live concurrency safety.
- `docs/api_examples.md` Capstone 2 section includes the note: "Worker tests use `AsyncMock` to replace the SQLAlchemy async session. `FOR UPDATE SKIP LOCKED` behavior and real transaction semantics require a live PostgreSQL instance, which is deferred to Capstone 6."
- `docs/capstone_status.md` known caveats list no-op handlers, `AsyncMock`-only sessions, and recovery non-budget-charging accurately.

**Verifier Aquinas finding (fix iteration 1):** Stale remaining-pass text was found in `README.md` (line ~5 current-state string and line ~64 remaining-passes list) and `docs/capstone_status.md` (remaining passes section) — all three still listed "Revision Work" as a remaining pass after Revision Work was already complete. Additionally, `app/services/worker.py` stub comments used non-ASCII em dashes (`—`) instead of ASCII hyphens.

No changes made to these files for overclaim in the original pass.

---

## Files changed

| File | Change |
|---|---|
| `app/services/worker.py` | Added stub comment to `_handle_email_mock_send` and `_handle_report_generate`; added recovery intent comment in `recover_stuck_jobs` loop |
| `docs/architecture.md` | Fixed stale "deferred to Capstone 2" Redis phrasing |
| `docs/capstone_status.md` | Added Revision Work date; updated status string to "Revision Work complete, NOT locked" |

No migration, schema, test, or route changes.

---

## Verification commands run

| Command | Result |
|---|---|
| `make lint` | PASS — All checks passed |
| `make test` | PASS — 80 passed |
| `uv lock --check` | PASS |

---

## Successful checks

- All 80 tests pass after code edits.
- Lint clean.
- Lock file consistent.

## Failed checks

None.

## Known risks

- Recovery indefinite-retry risk (no recovery-count cap) is documented as a known caveat and deferred. No change to behavior.
- `job_status.py` no-callers situation remains; deferred deliberately.

---

## Fix iteration 1 (Aquinas findings)

**Date:** 2026-06-06  
**Trigger:** Verifier Aquinas identified stale remaining-pass text and non-ASCII characters.

### Changes made

| File | Change |
|---|---|
| `README.md` line ~5 | Updated current-state string: "Proof Work complete" → "Proof Work and Revision Work complete"; "Revision, Portfolio, and lock-gate passes remain" → "Portfolio Work and lock-gate remain" |
| `README.md` line ~64 | Remaining passes list: removed "Revision" — now "Portfolio Work, lock-gate" only |
| `docs/capstone_status.md` remaining passes section | Removed "Revision Work" bullet; remaining: Portfolio Work and Final lock-gate |
| `app/services/worker.py` lines 32, 37 | Replaced non-ASCII em dash (`—`) with ASCII hyphen (`-`) in both stub comments |

### Verification commands

| Command | Result |
|---|---|
| `make lint` | PASS |
| `make test` | PASS — 80 passed |
| `uv lock --check` | PASS |

---

## Final status

**Revision Work complete (including fix iteration 1). Capstone 2 NOT locked. Portfolio Work and final lock-gate remain.**
