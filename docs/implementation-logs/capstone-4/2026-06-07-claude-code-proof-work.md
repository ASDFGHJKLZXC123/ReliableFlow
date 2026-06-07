# Capstone 4 Proof Work Log

- Role: Claude Code (Proof Work pass)
- Date: 2026-06-07
- Capstone: 4 (v0.5-saas-hardening)
- Status: Proof Work complete; Capstone 4 NOT locked

---

## What was done

Proof Work is a docs-only pass. No source files, tests, migrations, schemas, services,
config, pyproject.toml, or uv.lock were modified. All evidence below was collected
against the staged Core Build state (Parfit PASS, fix iteration 2).

Files created or updated in this pass:

| File | Change |
|------|--------|
| `docs/implementation-logs/capstone-4/2026-06-07-claude-code-proof-work.md` | Created (this file) |
| `docs/capstone_status.md` | Updated Capstone 4 section: Proof Work complete, NOT locked; Parfit PASS recorded |
| `README.md` | Updated Capstone 4 current-state wording: Core Build + Proof Work complete, NOT locked; removed stale "pre-build scoped" phrasing |
| `docs/api_examples.md` | Added Capstone 4 proof section (idempotency examples, honest caveats, command sequence) |

---

## Commands run and results

| Command | Result |
|---------|--------|
| `git diff --cached --check` | PASS -- exit 0, no whitespace errors |
| `git diff --check` | PASS -- exit 0, no whitespace errors |
| `make lint` | PASS -- `All checks passed!` |
| `make test` | PASS -- 130 passed in 0.68s |
| `uv lock --check` | PASS -- exit 0, lock file consistent |
| `uv run alembic heads` | PASS -- single head `0003` (no new migration in Capstone 4) |
| `uv run alembic upgrade head --sql` | PASS -- offline DDL printed for all tables through 0003; no schema changes in Capstone 4 |
| `uv run pytest tests/test_jobs.py tests/test_tenant_isolation.py` | PASS -- 31 passed in 0.45s |

---

## What is proven

- Lint is clean.
- All 130 tests pass, including:
  - 20 job tests (18 baseline + 2 new idempotency: `test_idempotency_atomic_conflict_returns_200`,
    `test_concurrent_idempotency_simulation_no_500`)
  - 11 tenant isolation tests (`tests/test_tenant_isolation.py`)
- Lock file is consistent with pyproject.toml.
- Alembic migration chain ends at `0003`; no schema changes needed for Capstone 4.
- Offline DDL matches expected schema through Capstone 3.
- `X-Api-Key` auth contract is preserved; no `Authorization: Bearer` alias introduced.
- `docs/api_key_auth.md` exists and documents the `X-Api-Key` contract,
  `is_revoked` field, 401 cases, and rationale for not switching to Bearer.
- IntegrityError recovery path is exercised in tests: mocked `IntegrityError` triggers
  rollback, re-fetch, and 200 response. The implementation does NOT use `ON CONFLICT`
  SQL syntax; it catches the exception at the application layer.

---

## What remains unproven

- **Live-DB concurrency proof.** No two concurrent real HTTP requests were issued against a
  live PostgreSQL instance to confirm the IntegrityError path fires under true race conditions.
  All concurrency coverage is through mocked `IntegrityError` injection. Deferred to Capstone 6.
- **Live-DB tenant isolation proof.** `tests/test_tenant_isolation.py` verifies query shape
  and route behavior using mocked DB sessions. No two real workspaces were created and probed
  against a live database. Deferred to Capstone 6.
- **Live migration apply.** `alembic upgrade head --sql` (offline DDL only) was run.
  No live PostgreSQL migration was executed. Deferred to Capstone 6.

---

## Verifier chain (Capstone 4 so far)

| Pass | Verifier | Outcome |
|------|----------|---------|
| Pre-Build scope | Avicenna | PASS |
| Core Build | Claude Code | -- |
| Core Build fix 1 | Claude Code | -- |
| Core Build | Parfit | FAIL (fix iteration 1) |
| Core Build fix 2 | Claude Code | -- |
| Core Build | Parfit | PASS (fix iteration 2) |
| Proof Work | Claude Code | -- (this log) |

---

## Remaining passes

- Independent Proof Work verification
- Revision Work
- Portfolio Work
- Final lock-gate (independent verification)
- Git tag and lock declaration for v0.5-saas-hardening

---

## Fix Iteration 1 (Singer FAIL -> corrections)

- Verifier: Singer
- Outcome: FAIL
- Issues found:
  1. Line ~46 stated `19 job tests (17 baseline + 2 new idempotency)`. Actual count is 20 tests in `tests/test_jobs.py` (18 baseline + 2 new). Corrected to `20 job tests (18 baseline + 2 new idempotency)`.
  2. `README.md` section header still read `Running Local Checks (Capstone 3)` despite the section documenting 130 tests including Capstone 4. Renamed to `Running Local Checks (through Capstone 4)`.
- Files changed: `docs/implementation-logs/capstone-4/2026-06-07-claude-code-proof-work.md`, `README.md`
- No source, test, migration, or config files touched.

---

## Fix Iteration 2 (Lead/Integrator stale comment correction)

- Verifier: Chandrasekhar -- PASS preserved (no source/test/config changes)
- Issue found by Lead/Integrator scan:
  `docs/api_examples.md` line ~648 stated `31 passed (19 job tests + 11 tenant isolation tests + 1 run_after test)`. The run_after test is one of the 20 job tests, not a separate third category. Breakdown was also using stale count of 19 job tests instead of 20.
- Fix: Updated comment to `31 passed (20 job tests + 11 tenant isolation tests)`.
- Files changed: `docs/api_examples.md`
- No source, test, migration, or config files touched.
