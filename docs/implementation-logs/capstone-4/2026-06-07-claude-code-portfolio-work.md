# Capstone 4 Portfolio Work -- Implementation Log

- Date: 2026-06-07
- Role: Claude Code (Portfolio Work pass)
- Scope: Docs/presentation only. No source, test, migration, config, pyproject, or uv.lock changes.

---

## What Was Done

Updated public-facing and internal documentation to reflect the completed Capstone 4 Core Build + Proof Work + Revision Work state. No code was written or modified.

---

## Files Changed

| File | Change |
|------|--------|
| `README.md` | Added `Portfolio Highlights (Capstone 4)` section above Capstone 3 highlights |
| `docs/architecture.md` | Added `Capstone 4 Hardening Notes` section (idempotency race recovery, tenant isolation, API key auth) above existing `Capstone 3 Caveats` |
| `docs/capstone_status.md` | Added Portfolio Work date, updated Status line, added Portfolio Work command results table, Portfolio Work caveats block, and this log to the implementation logs list |
| `docs/implementation-logs/capstone-4/2026-06-07-claude-code-portfolio-work.md` | This file (new) |

---

## Narrative Summary

The Portfolio Work pass documents Capstone 4's three deliverables in terms a reviewer or recruiter can evaluate:

1. **Idempotency race hardening** -- `IntegrityError` recovery against the existing partial unique index `(workspace_id, idempotency_key)`; rollback + tenant-scoped re-fetch + 200. The README and architecture doc both state plainly that this is application-layer recovery, not `ON CONFLICT`, and that live-DB concurrency proof is deferred.

2. **Tenant isolation audit** -- 11 cross-workspace tests in `tests/test_tenant_isolation.py`; query-shape and route-behavior verification via mocked sessions only; no live two-workspace proof claimed.

3. **API-key auth documentation** -- `docs/api_key_auth.md` (already written in Core Build) documents `X-Api-Key`, SHA-256 hashing, `api_keys.is_revoked` behavior, 401 cases, and the no-Bearer-alias decision. Architecture doc now summarizes this with accurate field name (`is_revoked`).

The README `Portfolio Highlights (Capstone 4)` section uses ASCII punctuation throughout (-- for em-dash, no curly quotes) and ends with an explicit honest-caveats block.

---

## Verification Commands Run

| Command | Result |
|---------|--------|
| `git diff --cached --check` | PASS -- exit 0 |
| `git diff --check` | PASS -- exit 0 |
| `make lint` | PASS -- All checks passed! |
| `make test` | PASS -- 130 passed |
| `uv lock --check` | PASS |
| `uv run alembic heads` | PASS -- single head `0003` |
| `uv run alembic upgrade head --sql` | PASS -- offline DDL for all tables through `0003`; no schema changes in Capstone 4 |
| `uv run pytest tests/test_jobs.py tests/test_tenant_isolation.py` | PASS -- 31 passed (20 job + 11 tenant) |

---

## Successful Checks

- All 130 tests pass.
- Lint clean.
- Lock file consistent.
- Alembic head stable at `0003` (no new migration in Capstone 4).
- Targeted pytest suite (31 tests) passes.
- No source files modified.

## Failed Checks

None.

---

## Known Risks and Caveats

- IntegrityError recovery path is exercised via mocked DB sessions only. The race condition is theoretically covered but not proven under live PostgreSQL concurrency. Live proof deferred to Capstone 6.
- Tenant isolation tests verify query shape and route isolation via mocked sessions; no live two-workspace database proof exists.
- No `INSERT ... ON CONFLICT` clause implemented; recovery is at the application layer.
- No `Authorization: Bearer` alias added in Capstone 4.
- `api_keys.is_revoked` is the correct column name (not `revoked`); architecture doc uses this accurately.
- No git tag applied; Capstone 4 is not locked.

---

## Final Status

**Portfolio Work: COMPLETE -- docs staged; final lock-gate remains.**

Capstone 4 overall status: Core Build + Proof Work + Revision Work + Portfolio Work complete. NOT locked (v0.5-saas-hardening). Final independent lock-gate outstanding.

---

## Fix Iteration 1 (2026-06-07)

**Trigger:** Locke verifier FAIL -- four stale documentation lines identified after initial Portfolio Work pass.

**Corrections made (docs only; no source/tests/migrations/configs touched):**

| File | Stale text | Corrected text |
|------|-----------|----------------|
| `README.md` (current-state line) | `Core Build + Proof Work + Revision Work complete, NOT locked` | `Core Build + Proof Work + Revision Work + Portfolio Work complete, NOT locked` |
| `README.md` (milestone table row) | `Portfolio Work and final lock-gate remain` | `Portfolio Work complete; final lock-gate remains` |
| `docs/capstone_status.md` (Capstone 4 row) | `Core Build + Proof Work + Revision Work complete, NOT locked` | `Core Build + Proof Work + Revision Work + Portfolio Work complete, NOT locked; final lock-gate remains` |
| `docs/architecture.md` (ApiKey model row) | `` `revoked` flag `` | `` `is_revoked` flag (`api_keys.is_revoked`) `` |

**Commands run after corrections:**

| Command | Result |
|---------|--------|
| `git diff --cached --check` | PASS -- exit 0 |
| `git diff --check` | PASS -- exit 0 |
| `make lint` | PASS |
| `make test` | PASS -- 130 passed |
| `uv lock --check` | PASS |
| `uv run alembic heads` | PASS -- single head `0003` |
| `uv run alembic upgrade head --sql` | PASS -- offline DDL for all tables through `0003` |
| `uv run pytest tests/test_jobs.py tests/test_tenant_isolation.py` | PASS -- 31 passed |

**Fix Iteration 1 Status: COMPLETE -- docs corrected and staged.**

---

## Fix Iteration 2 (2026-06-07)

**Trigger:** Boole verifier FAIL -- README.md top current-state line omitted the explicit `; final lock-gate remains` clause after the NOT locked parenthetical.

**Correction made (docs only; no source/tests/migrations/configs touched):**

| File | Stale text | Corrected text |
|------|-----------|----------------|
| `README.md` (current-state line) | `NOT locked (v0.5-saas-hardening, 2026-06-07):` | `NOT locked; final lock-gate remains (v0.5-saas-hardening, 2026-06-07):` |

**Commands run after correction:**

| Command | Result |
|---------|--------|
| `git diff --cached --check` | PASS -- exit 0 |
| `git diff --check` | PASS -- exit 0 |
| `make lint` | PASS |
| `make test` | PASS -- 130 passed |
| `uv lock --check` | PASS |
| `uv run alembic heads` | PASS -- single head `0003` |
| `uv run alembic upgrade head --sql` | PASS -- offline DDL for all tables through `0003` |
| `uv run pytest tests/test_jobs.py tests/test_tenant_isolation.py` | PASS -- 31 passed |

**Fix Iteration 2 Status: COMPLETE -- docs corrected and staged.**
