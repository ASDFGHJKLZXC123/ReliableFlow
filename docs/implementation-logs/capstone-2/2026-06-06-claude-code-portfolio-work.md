# Capstone 2 — Portfolio Work Implementation Log

- **Date:** 2026-06-06
- **Implementer:** Claude Code (Portfolio Work pass)
- **Status:** Portfolio Work complete — NOT locked. Final lock-gate remains.

---

## Scope

Documentation-only pass. No app source, tests, migrations, schemas, services, routes, or configs were modified.

---

## Files Changed

| File | Change |
|---|---|
| `README.md` | Updated current-state banner; added portfolio/resume bullet section; clarified caveats |
| `docs/capstone_status.md` | Added Portfolio Work date and status row for Capstone 2 |
| `docs/implementation-logs/capstone-2/2026-06-06-claude-code-portfolio-work.md` | This file |

`docs/architecture.md` and `docs/api_examples.md` were reviewed and required no changes — they already accurately describe the Capstone 2 implementation with honest caveats.

---

## Portfolio Narrative Summary

Capstone 2 delivers a PostgreSQL-backed background job worker with:

- **Row-level locking** via `SELECT … FOR UPDATE SKIP LOCKED` — jobs are claimed atomically; designed and intended to prevent duplicate processing across concurrent workers. Live PostgreSQL concurrency proof is deferred to Capstone 6 (worker tests use mocked async DB sessions only).
- **Exponential backoff retry** — four-step ladder (30 s / 2 min / 5 min / 15 min) with configurable jitter, pure Python with no I/O.
- **Dead-letter promotion** — jobs exceeding `max_attempts` are moved to `dead_letter` status; re-queueable in a future capstone.
- **Stuck-job recovery** — a separate recovery pass resets `running` jobs whose lock TTL has expired, guarding against worker crashes.
- **Graceful shutdown** — SIGTERM/SIGINT sets a shutdown flag; the poll loop drains the current job before exiting.
- **80 tests total** — 45 carried from Capstone 1 (8 auth + 17 jobs + 16 transitions + 4 health) + 35 Capstone 2 additions (14 retry unit tests + 20 mocked worker tests + 1 job route `run_after` test); all pass with mocked async DB sessions. No integration tests.

---

## Known Caveats

- All worker tests use `AsyncMock` (no live DB). `FOR UPDATE SKIP LOCKED` transaction semantics are unconfirmed against a real PostgreSQL instance. Deferred to Capstone 6.
- Migration DDL verified offline only (`alembic upgrade head --sql`). No live-DB migration run.
- Default job handlers (`email.mock_send`, `report.generate`) are no-ops. Real dispatch is future work.

---

## Expected Verifier Commands

```bash
make lint        # ruff check — expected: All checks passed
make test        # pytest — expected: 80 passed
uv lock --check  # expected: exit 0
```

---

## Fix Iteration 1 (2026-06-06)

Corrections applied after Lagrange verifier review. No source code, tests, migrations, or schemas were modified.

### Corrections

1. `docs/capstone_status.md` — Capstone 2 table row updated to read "Portfolio Work complete — NOT locked. Remaining: final lock-gate only."
2. `README.md` — Portfolio Highlights row-lock bullet qualified: claim now states the query is "designed and intended to prevent duplicate processing"; live PostgreSQL concurrency proof explicitly deferred to Capstone 6.
3. Portfolio work log row-lock narrative — same qualification applied.
4. Portfolio work log test count — corrected from "46 carried from Capstone 1" to "45 carried from Capstone 1" with full breakdown (8 auth + 17 jobs + 16 transitions + 4 health = 45).

### Command Results

| Command | Result |
|---|---|
| `make lint` | PASS — All checks passed |
| `make test` | PASS — 80 passed |
| `uv lock --check` | PASS — exit 0 |

---

## Lock-gate Doc Fix Iteration 1 (2026-06-06)

Corrections applied after Rawls verifier findings. No source code, tests, migrations, or schemas were modified.

### Corrections

1. `docs/capstone_status.md` — Capstone 2 scope column: replaced "worker integration tests" with "worker/retry unit tests" (accurate; all tests use mocked async DB sessions).
2. Portfolio work log test breakdown — removed false claim of "1 new worker integration test"; corrected to truthful breakdown: 45 carried from Capstone 1 + 35 Capstone 2 additions (14 retry unit tests + 20 mocked worker tests + 1 job route `run_after` test) = 80. No integration tests.

### Command Results

| Command | Result |
|---|---|
| `make lint` | PASS — All checks passed |
| `make test` | PASS — 80 passed |
| `uv lock --check` | PASS — exit 0 |

---

## Final Status

Portfolio Work complete. Capstone 2 is **NOT locked**. Final lock-gate (verifier + gate commands) remains.
