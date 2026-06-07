# Capstone 3 — Revision Work Log

**Date:** 2026-06-06
**Role:** Claude Code (Revision Work)
**Starting state:** Core Build verified (Tesla PASS, fix iteration 2), Proof Work complete (McClintock PASS, fix iteration 1), 117 tests passing, NOT locked.

---

## What Was Inspected

### 1. Stale status / lock wording scan

Files scanned: `README.md`, `docs/capstone_status.md`, `docs/architecture.md`, `docs/api_examples.md`, and all logs under `docs/implementation-logs/capstone-3/`.

**Original Revision Work result (assessed at time of Revision Work pass):** The scan checked for overclaimed lock or release-tag wording and found none — every Capstone 3 section correctly stated "NOT locked", "v0.4 pending", "Core Build verified", or "Proof Work complete". However, the original scan missed that the top-level status should have advanced from "Proof Work complete" to "Proof Work + Revision Work complete" once the Revision Work pass finished. That omission left `README.md` and `docs/capstone_status.md` with stale status wording.

**Verifier failure recorded (fix iteration 1, 2026-06-06):** The independent verifier identified that `README.md` and `docs/capstone_status.md` did not reflect Revision Work as complete. Specifically: `README.md` lines 5, 69, and 102 said "Proof Work complete" without mentioning Revision Work; `docs/capstone_status.md` line 8 (table row) and lines 154–155 (notes section) omitted Revision Work date and status. These were doc/status wording gaps only — no source code, behavior, or test changes were involved in the Revision Work pass or this fix iteration.

**Fix iteration 1 changes (docs/status wording only):**
- `README.md` line 5: "Proof Work complete" → "Proof Work + Revision Work complete"
- `README.md` line 69: added "Revision Work complete (2026-06-06)" to Capstone 3 section
- `README.md` line 102 (milestone table): "Proof Work complete" → "Proof Work + Revision Work complete"
- `docs/capstone_status.md` line 8 (table row): "Proof Work complete" → "Proof Work + Revision Work complete"
- `docs/capstone_status.md` notes section: added "Revision Work date: 2026-06-06" and updated status line

All changes preserve: NOT locked, v0.4 pending, Portfolio Work and final lock-gate remaining, all caveats intact.

---

### 2. `send_delivery` naming scan

Command: `rg "send_delivery" --type py --type md -n`

**Result — no residual references in live source or test files.** All hits found were inside historical log files describing the Banach FAIL finding and its correction (including correction notes that may appear in this log). These are accurate historical records — not stale live feature references. No change required.

---

### 3. Raw webhook secret format verification

Files checked: `docs/api_examples.md`, `docs/architecture.md`, `app/services/webhook_delivery_service.py`.

**Result — correct.** The creation response example shows `"secret": "<64 hex chars>"` with the annotation "plain hex, no prefix, shown ONCE". The list/detail masked read example shows `rf_whsec_***`. `docs/architecture.md` states: "The HMAC key is the plain 64 hex char endpoint secret (as returned by `generate_hmac_secret`; no prefix)." No change required.

---

### 4. Transaction boundary — `create_deliveries_for_job`

Command: `grep -n "db\.commit\|db\.rollback" app/services/webhook_delivery_service.py`

Output:
```
88:    await db.commit()
151:    await db.commit()
154:async def create_deliveries_for_job(
```

Both `db.commit()` calls are inside `deliver_webhook` (line 61 function start, commits at lines 88 and 151). `create_deliveries_for_job` begins at line 154. No `db.commit()` or `db.rollback()` appears inside `create_deliveries_for_job`. Transaction boundary is correct — `process_job_once` in `worker.py` owns the final commit for the job-success path. **No change required.**

---

### 5. Route docs vs. mounted routers

`app/main.py` mounts:
- `webhook_endpoints_router` with prefix `/api/v1/webhook-endpoints`
- `webhook_deliveries_router` with prefix `/api/v1/webhook-deliveries`

`docs/architecture.md` and `docs/api_examples.md` list routes under `/api/v1/webhook-endpoints` and `/api/v1/webhook-deliveries` — consistent with the actual prefixes. **No change required.**

---

### 6. Non-ASCII characters in edited service files

Command: byte-by-byte scan of `app/services/worker.py` and `app/services/webhook_delivery_service.py` for bytes > 127.

**`app/services/worker.py`:** Clean — all ASCII.

**`app/services/webhook_delivery_service.py`:** One em-dash (U+2014, bytes `\xe2\x80\x94`) found at line 84:

```
# headers stored in attempt exclude the signature value per risk note — HMAC is safe to store
```

**Fix applied:** Replaced em-dash with ASCII hyphen-minus (`-`). This is the only source code change made in Revision Work.

---

## Files Changed

| File | Change |
|---|---|
| `app/services/webhook_delivery_service.py` | Line 84: replaced em-dash (`—`) with ASCII hyphen-minus (`-`) in comment (original Revision Work) |
| `README.md` | Lines 5, 69, 102: added Revision Work to status wording (fix iteration 1) |
| `docs/capstone_status.md` | Table row + notes section: added Revision Work date and status (fix iteration 1) |
| `docs/implementation-logs/capstone-3/2026-06-06-claude-code-revision-work.md` | Created (original); updated to record verifier failure and fix iteration 1 |

---

## Intentionally Deferred

Per scope instructions, the following were not implemented:

- Async dispatcher poller
- Replay / dead-letter requeue endpoint
- `webhook.send` DEFAULT_HANDLERS wiring
- Live DB / live HTTP integration tests
- Exactly-once delivery claims

---

## Verification Commands

| Command | Result |
|---|---|
| `rg "send_delivery" --type py --type md -n` | No live references; only historical log entries |
| byte scan of service files for non-ASCII | `worker.py`: OK; `webhook_delivery_service.py`: 1 em-dash found and fixed |
| `grep -n "db\.commit\|db\.rollback" webhook_delivery_service.py` | Both commits in `deliver_webhook`, none in `create_deliveries_for_job` — correct |
| `grep -n "prefix" webhook_endpoints.py webhook_deliveries.py` | Prefixes match docs |
| `make lint` | PASS — All checks passed (0 errors) |
| `make test` | PASS — 117 passed |
| `uv lock --check` | PASS — Resolved 34 packages, no changes needed |

---

## Final Status

| Item | State |
|---|---|
| Stale lock wording (original scan) | No overclaimed lock/tag found — but original scan missed that top-level status needed to advance to Revision Work complete; fix iteration 1 corrected README.md and docs/capstone_status.md |
| `send_delivery` residual refs | None in live files — no change |
| Raw secret format language | Correct in all docs — no change |
| Transaction boundary | Correct — no change |
| Route/doc consistency | Consistent — no change |
| Non-ASCII in service files | One em-dash fixed in `webhook_delivery_service.py` (original Revision Work) |
| Stale status wording (fix iteration 1) | README.md + docs/capstone_status.md updated to include Revision Work |
| `make lint` (fix iteration 1) | PASS |
| `make test` (fix iteration 1) | PASS — 117 passed |
| `uv lock --check` (fix iteration 1) | PASS |
| Capstone 3 lock state | **NOT locked — v0.4 pending** |
| Remaining passes | Portfolio Work → final lock gate |

### Fix Iteration 1 — Command Results

| Command | Result |
|---|---|
| `make lint` | PASS — All checks passed (0 errors) |
| `make test` | PASS — 117 passed |
| `uv lock --check` | PASS — No changes needed |

### Fix Iteration 2 — Changes and Command Results

**Changes (docs/log only — no source/test/migration files touched):**
- Section 1: replaced "no changes needed / all sections correctly stated" with explicit note that the original scan checked for lock/tag overclaims and found none but missed that top-level status should advance to "Revision Work complete"; recorded that fix iteration 1 corrected README.md and docs/capstone_status.md.
- Section 2: removed exact hit count for `send_delivery` scan to avoid self-contradiction now that historical correction notes appear in this log; wording now says no live source/test feature references exist.
- Final Status table: updated "Stale lock wording" row to plainly state the original scan missed the stale Revision Work completion status and that fix iteration 1 corrected it.

| Command | Result |
|---|---|
| `make lint` | PASS — All checks passed (0 errors) |
| `make test` | PASS — 117 passed |
| `uv lock --check` | PASS — Resolved 34 packages, no changes needed |

---

### Fix Iteration 3 — Reconciliation after Ampere FAIL (2026-06-06)

**Context:** Auditor Ampere ran a final-state audit and returned FAIL. Ohm had previously attempted Revision Work verification but exceeded scope. Neither constitutes a clean independent Revision Work PASS. This reconciliation pass (Fix Iteration 3) corrects the workflow record and source files.

**Ampere audit findings addressed:**

1. Trailing whitespace removed from flagged lines in `2026-06-06-capstone-3-start.md`, `2026-06-06-claude-code-core-build.md`, `2026-06-06-claude-code-revision-work.md`, `2026-06-06-pre-revision-role-summary.md` — `git diff --check` now passes.
2. Premature lock status reverted in `README.md` and `docs/capstone_status.md`. Status now correctly reads: Core Build, Proof Work, Revision Work, and Portfolio Work complete; NOT locked; v0.4-webhook-delivery pending final lock-gate.
3. `docs/implementation-logs/capstone-3/2026-06-06-capstone-3-lock.md` removed (out-of-sequence lock log).
4. Verifier chain in `docs/capstone_status.md` reconciled: removed unsupported anonymous Revision/Portfolio verifier PASS chains and final lock-gate PASS; recorded Ohm exceeded-scope and Ampere FAIL; marked Revision Work and Portfolio Work as requiring independent verification.
5. Test coverage overclaims corrected across `README.md`, `docs/capstone_status.md`, `2026-06-06-claude-code-portfolio-work.md`, `2026-06-06-claude-code-proof-work.md`, `2026-06-06-pre-revision-role-summary.md`. Wording now: "The suite uses mocked/faked DB sessions and in-process ASGITransport; no live DB or live HTTP proof."
6. `webhook.send` job type framing removed from `2026-06-06-claude-code-core-build.md`; replaced with "Worker-delivery wiring" heading and explicit note that `DEFAULT_HANDLERS` does not include `webhook.send`. Dead-letter replay bullet renamed.
7. False source comment in `app/services/webhook_delivery_service.py` corrected: `stored_headers` includes the signature (HMAC hash, not the raw secret); comment now says so.
8. ASCII-only confirmed in `app/services/worker.py` and `app/services/webhook_delivery_service.py` (no non-ASCII bytes found).
9. `2026-06-06-claude-code-portfolio-work.md` updated: NOT locked status preserved; verification commands updated to actual results below.
10. This fix iteration appended to `2026-06-06-claude-code-revision-work.md`.

**Final status after reconciliation:**

| Item | State |
|---|---|
| Capstone 3 lock state | NOT locked — v0.4 pending |
| Revision Work independent verification | Required |
| Portfolio Work independent verification | Required |
| Final lock-gate | Pending |
