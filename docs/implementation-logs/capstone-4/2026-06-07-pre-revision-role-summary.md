# Capstone 4 -- Pre-Revision Role Summary

- **Date:** 2026-06-07
- **Role:** Claude Code / Docs (Pre-Revision pass)
- **Release label:** v0.5-saas-hardening
- **Status:** Pre-Build + Core Build + Proof Work complete; Revision Work NOT yet started; NOT locked

---

## 1. Role-by-Role Table

| Pass | Role / Agent | Outcome |
|------|-------------|---------|
| Pre-Build scope (docs) | Claude Code (docs) | Scope log created; capstone_status.md + README.md updated |
| Pre-Build verification | Avicenna | FAIL -> fix iteration 1 -> **PASS** |
| Core Build (implementation) | Claude Code | jobs.py hardened; 13 new tests; api_key_auth.md created |
| Core Build verification attempt 1 | Gauss | FAIL -> fix iteration 1 |
| Core Build fix 1 | Claude Code | is_revoked wording; ON CONFLICT -> IntegrityError; alembic command added; tenant docstring narrowed |
| Core Build verification attempt 2 | Sagan | FAIL -> fix iteration 2 |
| Core Build fix 2 | Claude Code | capstone_status.md scoped deliverables reworded |
| Core Build final verification | Parfit | **PASS** (fix iteration 2) |
| Proof Work (docs) | Claude Code | api_examples.md + README + capstone_status + proof log updated |
| Proof Work verification attempt 1 | Singer | FAIL -> fix iteration 1 |
| Proof Work fix 1 | Claude Code | Job test count corrected (19->20); README section header updated |
| Proof Work verification | Chandrasekhar | **PASS** |
| Proof Work fix 2 (Lead/Integrator scan) | Lead/Integrator | api_examples.md breakdown corrected (stale count) |
| Proof Work re-verification | Hypatia | **PASS** |

---

## 2. Files Changed by Each Role

### Pre-Build (Claude Code docs)

| File | Action |
|------|--------|
| `docs/implementation-logs/capstone-4/2026-06-07-capstone-4-start.md` | Created |
| `docs/capstone_status.md` | Capstone 4 row added (In Progress / Pre-Build scoped) |
| `README.md` | Current-state line + milestone row updated |

### Pre-Build fix iteration 1 (Avicenna FAIL -> Claude Code fix)

| File | Action |
|------|--------|
| `docs/implementation-logs/capstone-4/2026-06-07-capstone-4-start.md` | Auth dep path corrected; key format corrected; 117-test auth claim narrowed |

### Core Build (Claude Code implementation)

| File | Action |
|------|--------|
| `app/api/routes/jobs.py` | IntegrityError import + recovery block in `create_job` |
| `tests/test_jobs.py` | 2 new idempotency tests |
| `tests/test_tenant_isolation.py` | Created -- 11 tenant isolation tests |
| `docs/api_key_auth.md` | Created -- API-key auth documentation |
| `docs/capstone_status.md` | Core Build section added |
| `README.md` | Current-state + test count updated (117->130) |
| `docs/implementation-logs/capstone-4/2026-06-07-claude-code-core-build.md` | Created |

### Core Build fix iteration 1 (Gauss FAIL -> Claude Code fix)

| File | Action |
|------|--------|
| `docs/api_key_auth.md` | `is_active` -> `is_revoked` everywhere |
| `README.md` | "atomic ON CONFLICT" -> "IntegrityError recovery" |
| `docs/capstone_status.md` | Same ON CONFLICT -> IntegrityError fix; alembic sql command row added |
| `docs/implementation-logs/capstone-4/2026-06-07-claude-code-core-build.md` | Revocation wording; alembic row; tenant isolation description narrowed |
| `tests/test_tenant_isolation.py` | Top docstring narrowed; workspace_id assertion added to delete test |

### Core Build fix iteration 2 (Sagan FAIL -> Claude Code fix)

| File | Action |
|------|--------|
| `docs/capstone_status.md` | Scoped deliverables item 1 reworded (ON CONFLICT -> IntegrityError recovery) |

### Proof Work (Claude Code docs)

| File | Action |
|------|--------|
| `docs/implementation-logs/capstone-4/2026-06-07-claude-code-proof-work.md` | Created |
| `docs/capstone_status.md` | Proof Work section + Parfit PASS recorded |
| `README.md` | "pre-build scoped" phrasing removed; Proof Work complete noted |
| `docs/api_examples.md` | Capstone 4 proof section added |

### Proof Work fix iteration 1 (Singer FAIL -> Claude Code fix)

| File | Action |
|------|--------|
| `docs/implementation-logs/capstone-4/2026-06-07-claude-code-proof-work.md` | Job test count 19->20 |
| `README.md` | Section header "Running Local Checks (Capstone 3)" -> "(through Capstone 4)" |

### Proof Work fix iteration 2 (Lead/Integrator scan)

| File | Action |
|------|--------|
| `docs/api_examples.md` | Breakdown comment corrected: `19 job tests` -> `20 job tests`; removed stale `run_after` category |

---

## 3. Command Evidence Accepted So Far

### Final accepted state (Hypatia PASS -- Proof Work complete)

| Command | Result |
|---------|--------|
| `git diff --cached --check` | PASS -- exit 0 |
| `git diff --check` | PASS -- exit 0 |
| `make lint` | PASS -- `All checks passed!` |
| `make test` | PASS -- 130 passed |
| `uv lock --check` | PASS |
| `uv run alembic heads` | PASS -- single head `0003` |
| `uv run alembic upgrade head --sql` | PASS -- offline DDL through `0003`; no schema changes in Capstone 4 |
| `uv run pytest tests/test_jobs.py tests/test_tenant_isolation.py` | PASS -- 31 passed (20 job + 11 tenant) |

Test breakdown: 130 total = 117 baseline (Capstones 0-3) + 2 new idempotency + 11 new tenant isolation.

---

## 4. Known Caveats and Non-Goals

### Caveats

- **No live-DB concurrency proof.** IntegrityError recovery is exercised via mocked `SAIntegrityError` only. A real two-connection race against a live PostgreSQL instance has not been tested. Deferred to Capstone 6.
- **No live-DB tenant isolation proof.** `tests/test_tenant_isolation.py` checks query shape and route behavior via mocked sessions. No live two-workspace DB proof. Deferred to Capstone 6.
- **Offline migration only.** `alembic upgrade head --sql` DDL was verified offline; no live-DB migration was applied. Deferred to Capstone 6.
- **asyncio.gather simulation.** The concurrent test uses a session-factory iterator; it is not a true parallel HTTP load test. Single-threaded async interleaving only.
- **Tenant isolation test fragility.** Assertions like `"workspace_id" in str(stmt).lower()` depend on SQLAlchemy string representation. Stable for current ORM usage; could break if queries are restructured.
- **`app/services/job_status.py` re-export.** No callers at this scope. Flagged since Capstone 1 as removable; still present. Safe to remove in Revision Work if confirmed zero callers.

### Non-Goals for Capstone 4

- Scheduler / cron / recurring jobs -> Capstone 5
- `audit_events` table -> Capstone 5/6
- Rate-limit middleware / placeholder -> Capstone 5/6
- `Authorization: Bearer` header alias -> future capstone
- Live-DB integration tests -> Capstone 6
- `FOR UPDATE SKIP LOCKED` concurrency proof -> Capstone 6
- `INSERT ... ON CONFLICT` SQL syntax -> not what Core Build implemented; considered in Pre-Build as a candidate, not adopted
- Admin dashboard / observability (structured logs, metrics) -> Capstone 5/6

---

## 5. Revision Work Candidate Checklist

The following items must be assessed before Revision Work is considered complete. They are checks
only -- scope discipline applies; nothing outside Capstone 4 docs/code may be modified.

### Doc accuracy sweeps

- [ ] **Stale "pre-build scoped" claims** -- scan all Capstone 4 docs and README for any remaining
  "pre-build scoped" phrasing that should now read "Core Build complete" or "Proof Work complete".
- [ ] **Stale `ON CONFLICT` current-state claims** -- confirm no Capstone 4 doc or comment still
  describes the implementation as `INSERT ... ON CONFLICT`. Historical references in fix-iteration
  records or clearly-marked Pre-Build planning sections are acceptable.
- [ ] **Stale test counts** -- confirm all test count references in Capstone 4 docs and README
  agree on 130 total / 20 job tests / 11 tenant isolation tests / 31 targeted.

### README milestone row

- [ ] Assess whether the README Capstone 4 milestone row clearly distinguishes Core Build complete,
  Proof Work complete, and remaining work (Revision, Portfolio, lock-gate). Update if the row is
  ambiguous about what is done vs. what remains.

### Tenant isolation test wording strength

- [ ] Review `tests/test_tenant_isolation.py` module docstring and test docstrings.
  Confirm no test claims live two-workspace proof. Wording should describe query-shape and
  route-behavior verification via mocked sessions only.

### API-key docs `is_revoked` consistency

- [ ] Verify `docs/api_key_auth.md` uses `is_revoked` (not `is_active`) consistently throughout.
  Gauss FAIL fix iteration 1 addressed this; confirm no residual `is_active` references remain.

### Non-ASCII punctuation normalization

- [ ] Check all new Capstone 4 docs and code comments for non-ASCII punctuation (curly quotes,
  en-dash, em-dash, non-breaking spaces). Normalize to ASCII equivalents if found.

### `app/services/job_status.py` re-export deferral

- [ ] Grep for callers of `job_status.py` re-exports. If zero callers: assess whether removal
  is safe and within Capstone 4 scope (i.e., no risk of breaking a future-milestone consumer).
  If in scope and safe, remove. If deferred, explicitly note the deferral in the Revision Work log.
  Do not remove if any caller exists or if removal touches code outside Capstone 4 scope.

---

## 6. Final Line

**Pre-Revision summary complete. Revision Work has not started. Capstone 4 is NOT locked.**

---

## Files Changed (this pass)

| File | Action |
|------|--------|
| `docs/implementation-logs/capstone-4/2026-06-07-pre-revision-role-summary.md` | Created (this file) |
| `docs/capstone_status.md` | Implementation logs list updated to include this file |

## Verification Commands Run

See section 7 below.

## Successful Checks

All eight commands passed. 130 tests pass; 31 targeted tests pass. Lint clean. Lock consistent. Alembic single head `0003`.

## Failed Checks

None anticipated (docs-only pass).

## Suspected Causes for Failures

N/A.

## Known Risks

Docs-only pass. No source, tests, migrations, or configs modified.

---

## Section 7 -- Command Results

| Command | Result |
|---------|--------|
| `git diff --cached --check` | PASS -- exit 0 |
| `git diff --check` | PASS -- exit 0 |
| `make lint` | PASS -- `All checks passed!` |
| `make test` | PASS -- 130 passed |
| `uv lock --check` | PASS -- exit 0, lock file consistent |
| `uv run alembic heads` | PASS -- single head `0003` |
| `uv run alembic upgrade head --sql` | PASS -- offline DDL through `0003`; no schema changes in Capstone 4 |
| `uv run pytest tests/test_jobs.py tests/test_tenant_isolation.py` | PASS -- 31 passed (20 job + 11 tenant) |
