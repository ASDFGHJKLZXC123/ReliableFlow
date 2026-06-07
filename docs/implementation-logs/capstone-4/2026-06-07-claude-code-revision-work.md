# Capstone 4 -- Revision Work Log

- Date: 2026-06-07
- Role: Claude Code / Revision Work
- Capstone: 4 (v0.5-saas-hardening)
- Status: Revision Work complete; Capstone 4 NOT locked

---

## What Was Inspected

1. Pre-revision summary (`2026-06-07-pre-revision-role-summary.md`) -- all checklist items reviewed.
2. Core Build log (`2026-06-07-claude-code-core-build.md`) -- wording, fix iterations, caveats.
3. Proof Work log (`2026-06-07-claude-code-proof-work.md`) -- command results, what is/is not proven.
4. `README.md` -- current-state line, milestones table, test counts.
5. `docs/capstone_status.md` -- Capstone 4 section status, scoped deliverables, test counts.
6. `docs/api_examples.md` -- Capstone 4 proof section, test breakdown comments, is_active references.
7. `docs/api_key_auth.md` -- is_revoked consistency, X-Api-Key contract, Bearer alias statement.
8. `app/api/routes/jobs.py` -- IntegrityError recovery block (source not changed).
9. `tests/test_jobs.py` -- idempotency test wording (not changed).
10. `tests/test_tenant_isolation.py` -- docstrings, cross-workspace claim strength (not changed).
11. `app/services/job_status.py` -- caller scan (see below).

---

## Checklist Results

### Stale "pre-build scoped" claims

Scan of README.md, docs/capstone_status.md, docs/api_examples.md: no remaining current-state
"pre-build scoped" phrasing found. All "pre-build" mentions are historical section headers in
log files. PASS.

### Stale ON CONFLICT current-state claims

Two remaining references found:
- `docs/capstone_status.md:259`: "(`INSERT ... ON CONFLICT` was a candidate option considered
  in Pre-Build planning but was not what Core Build implemented.)" -- clearly marked as
  historical/not-implemented. Acceptable.
- `docs/api_examples.md:540`: "It does NOT use `INSERT ... ON CONFLICT` SQL syntax." --
  explicitly negated. Acceptable.

No stale current-state ON CONFLICT claims. PASS.

### Stale test counts

All count references checked: 130 total / 20 job tests / 11 tenant isolation / 31 targeted.
No stale counts found. PASS.

### README milestone row

Updated Capstone 4 row to read "Core Build + Proof Work + Revision Work complete, NOT locked;
Portfolio Work and final lock-gate remain." Updated current-state header line to match.

### Tenant isolation test wording

`tests/test_tenant_isolation.py` module docstring reviewed. Wording says "query-shape and
route-behavior verification via mocked DB sessions" with explicit "no live two-workspace DB
proof" caveat. No overclaim of live proof. PASS.

### API-key docs is_revoked consistency

`docs/api_key_auth.md` reviewed -- uses `is_revoked = true` and `api_keys.is_revoked`
throughout. No `is_active` references. `is_active` found in `docs/api_examples.md` lines 342,
354, 395, 397 -- these refer to `WebhookEndpoint.is_active` (the enable/disable field for
webhook endpoints), not to `api_keys`. Correct usage; no fix needed. PASS.

### Non-ASCII punctuation normalization

New Capstone 4 log files contained non-ASCII: em-dash (U+2014), en-dash (U+2013), right arrow
(U+2192), ellipsis (U+2026), greater-or-equal (U+2265). All normalized to ASCII equivalents
in the four Capstone 4 implementation log files. See "Files Changed" below.

`docs/api_key_auth.md` and `tests/test_tenant_isolation.py` were already ASCII-clean. No
changes needed.

`README.md`, `docs/capstone_status.md`, `docs/api_examples.md` contain non-ASCII inherited
from pre-Capstone-4 content (em-dashes, checkmarks, ellipses in Capstone 0-3 sections).
These are not "new Capstone 4 files"; scope does not require rewriting old content for style.
Not changed (except the current-state line update in README.md, which now uses `--` instead
of the pre-existing em-dash).

### `app/services/job_status.py` caller scan

Command: `grep -rn "from app.services.job_status|import job_status" app/ tests/ --include="*.py"`
Result: zero callers in source or test code.

Additional scan found `docs/api_examples.md:281` contains a documented import check command:
`python -c "from app.services.job_status import ..."`. This is a user-facing example command
that would fail if the file were removed.

Also, `docs/capstone_status.md` Capstone 2 and Capstone 3 lock-gate sections include
`import checks (... job_status ...)` in historical PASS records. These are locked-capstone
records that must not be modified.

Decision: Removal deferred. The file has zero runtime callers but is referenced in a
documented example command and historical lock records. Updating those without broader
review would touch locked capstone documentation. Flagged for cleanup in a future capstone.

---

## Files Changed

| File | Change |
|------|--------|
| `docs/implementation-logs/capstone-4/2026-06-07-capstone-4-start.md` | Non-ASCII normalized (em-dash -> --, arrow -> ->, ellipsis -> ..., en-dash -> -, >= for >=) |
| `docs/implementation-logs/capstone-4/2026-06-07-claude-code-core-build.md` | Non-ASCII normalized |
| `docs/implementation-logs/capstone-4/2026-06-07-claude-code-proof-work.md` | Non-ASCII normalized |
| `docs/implementation-logs/capstone-4/2026-06-07-pre-revision-role-summary.md` | Non-ASCII normalized |
| `docs/capstone_status.md` | Status updated to include Revision Work; summary table row updated; Revision Work command results + caveats added; implementation log list updated |
| `README.md` | Current-state line + milestones table row updated to include Revision Work complete |
| `docs/implementation-logs/capstone-4/2026-06-07-claude-code-revision-work.md` | Created (this file) |

---

## Files Deliberately Not Changed

| File | Reason |
|------|--------|
| `app/api/routes/jobs.py` | Source correct; IntegrityError recovery preserved as-is |
| `tests/test_jobs.py` | Tests correct; no wording issues found |
| `tests/test_tenant_isolation.py` | Docstrings correct; no overclaim of live proof |
| `docs/api_key_auth.md` | Already ASCII-clean; is_revoked consistent throughout |
| `docs/api_examples.md` | is_active references are for WebhookEndpoint (correct); pre-Capstone-4 non-ASCII not in scope |
| `app/services/job_status.py` | Removal deferred (see above) |
| All Capstone 0-3 logs | Out of scope: no edits to historical locked-capstone logs |

---

## Command Results

| Command | Result |
|---------|--------|
| `git diff --cached --check` | PASS -- exit 0 |
| `git diff --check` | PASS -- exit 0 |
| `make lint` | PASS -- All checks passed! |
| `make test` | PASS -- 130 passed |
| `uv lock --check` | PASS -- exit 0, lock file consistent |
| `uv run alembic heads` | PASS -- single head `0003` |
| `uv run alembic upgrade head --sql` | PASS -- offline DDL for all tables through `0003`; no schema changes in Capstone 4 |
| `uv run pytest tests/test_jobs.py tests/test_tenant_isolation.py` | PASS -- 31 passed (20 job + 11 tenant) |

---

## Successful Checks

- All 130 tests pass; no regressions.
- 31 targeted Capstone 4 tests pass (20 job + 11 tenant isolation).
- Lint clean.
- Lock file consistent.
- Alembic single head `0003`; no schema changes.
- No stale pre-build scoped wording in current-state context.
- No stale ON CONFLICT current-state claims.
- Test counts consistent: 130 total / 20 job / 11 tenant / 31 targeted.
- is_revoked used correctly in api_key_auth.md; is_active in api_examples.md is for webhook endpoints (correct field name).
- Non-ASCII normalized in all new Capstone 4 log files.

---

## Failed Checks

None.

---

## Known Caveats

- `app/services/job_status.py` removal deferred to a future capstone.
- No live-DB concurrency or tenant isolation proof (deferred to Capstone 6).
- Non-ASCII punctuation in README.md, capstone_status.md, api_examples.md (pre-Capstone-4 content) not normalized; out of scope.

---

## Remaining Passes

- Portfolio Work
- Final independent lock-gate verification
- Git tag and lock declaration for v0.5-saas-hardening

---

## Final Status

**Capstone 4 Revision Work COMPLETE. 130 tests pass. NOT locked.**
