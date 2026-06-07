# Capstone 1 Proof Work Log

**Date:** 2026-06-06
**Role:** Claude Code — proof/documentation pass (no source code edits)
**Scope:** Capstone 1 Job API + auth vertical slice

---

## What was done

Reviewed the Capstone 1 implementation and wrote proof artifacts to document and demonstrate the working vertical slice. No source code was modified during this proof/documentation pass; the only files changed were `docs/api_examples.md`, `README.md`, and this proof log.

---

## Files inspected

| File | Purpose |
|---|---|
| `app/api/deps.py` | `require_workspace` dependency — hashes `X-Api-Key`, looks up `APIKey` by hash, rejects if missing or revoked |
| `app/api/routes/jobs.py` | `POST /api/v1/jobs`, `GET /api/v1/jobs`, `GET /api/v1/jobs/{job_id}` — tenant-scoped, idempotency-aware |
| `app/schemas/job.py` | `JobCreate`, `JobRead`, `JobListRead` — `job_type` regex validation, payload non-empty, idempotency_key length guards |
| `app/core/security.py` | `generate_api_key`, `hash_api_key`, `verify_api_key`, `key_prefix` |
| `scripts/seed.py` | Creates demo workspace + API key, prints raw key once, stores only hash |
| `scripts/create_api_key.py` | Creates additional keys for an existing workspace slug |
| `tests/test_auth.py` | 8 auth tests: key generation, hash determinism, verify helper, 401 cases, valid-key passthrough |
| `tests/test_jobs.py` | 17 job tests: create 201, validation 422s, list empty/items/filter/invalid, get/404/invalid-uuid, idempotency 201/200/422s |
| `tests/test_transitions.py` | 16 transition tests: valid/invalid state pairs, terminal states, all statuses covered |
| `docs/api_examples.md` | Updated with Capstone 1 examples (this pass) |
| `README.md` | Updated Capstone 1 status (this pass) |
| `docs/ReliableFlow_Build_Workflow.md` | Capstone overview and proof-work definition |
| `docs/implementation-logs/capstone-1/2026-06-06-capstone-1-start.md` | Pre-build log confirming scope |

---

## Files changed

| File | Change |
|---|---|
| `docs/api_examples.md` | Added full Capstone 1 section: seed/key flow, POST with and without idempotency_key, duplicate idempotency returns 200, GET list, status filter, GET by ID, 404, auth 401 cases, validation 422 cases, proof command sequence |
| `docs/implementation-logs/capstone-1/2026-06-06-claude-code-proof-work.md` | This file |
| `README.md` | Updated current-state line and milestones table so Capstone 1 is shown as in-progress, not future |

---

## What was proven

### Authentication layer (`app/api/deps.py`)

- `require_workspace` reads `X-Api-Key` header, SHA-256-hashes it, looks up `APIKey` row with `selectinload` of `workspace`.
- Missing header → `401 Missing API key`.
- No matching hash → `401 Invalid API key`.
- `is_revoked=True` → `401 API key has been revoked`.
- Valid key → returns `Workspace` ORM object; all downstream queries are scoped to `workspace.id`.

### Job routes (`app/api/routes/jobs.py`)

- `POST /api/v1/jobs` — creates job at `pending` status; if `idempotency_key` provided, queries for an existing job in the same workspace first; on match sets response code to `200` and returns the existing job without inserting.
- `GET /api/v1/jobs` — returns `{items, total}` paginated with optional `?status=` filter; ordered by `created_at DESC`.
- `GET /api/v1/jobs/{job_id}` — workspace-scoped lookup; `404` if not found or belongs to another workspace.

### Schemas (`app/schemas/job.py`)

- `job_type` validated against `^[a-zA-Z0-9_.-]{1,200}$`.
- `payload` must be a non-empty dict.
- `idempotency_key` must be 1–255 characters if provided.

### State machine (`app/services/transitions.py`)

- Valid transitions proven: `pending→running`, `pending→canceled`, `running→succeeded`, `running→failed`, `running→canceled`, `failed→dead_letter`, `failed→pending`.
- Terminal states (`succeeded`, `dead_letter`, `canceled`) have no outgoing transitions.

### Test count

| File | Tests |
|---|---|
| `test_auth.py` | 8 |
| `test_jobs.py` | 17 |
| `test_transitions.py` | 16 |
| `test_health.py` (Capstone 0) | 4 |
| **Full suite total** | **45** |

Capstone 1-specific test files (auth + jobs + transitions) total 41 tests.

---

## Verification commands — expected results

These are the commands the verifier should run (and that passed in the Core Build Tesla verifier pass):

```bash
make lint
# Expected: exit 0, no Ruff errors

make test
# Expected: 45 passed, 0 failed, 0 errors

uv lock --check
# Expected: exit 0 (pyproject.toml and uv.lock are consistent)

uv run alembic heads
# Expected: one head revision line (requires PYTHONPATH / DB URL resolvable; offline OK for listing heads)

uv run alembic upgrade head --sql
# Expected: DDL SQL for workspaces, api_keys, jobs, job_attempts printed to stdout
# (Proves migration shape without a live database)
```

### Tesla verifier PASS summary (Core Build)

| Check | Result |
|---|---|
| `make lint` | PASS |
| `make test` (45 tests) | PASS |
| `uv lock --check` | PASS |
| `uv run alembic heads` | PASS |
| `uv run alembic upgrade head --sql` | PASS — DDL confirmed correct shape |

---

## Known concerns / remaining risks

- **No live-DB integration test:** all 45 tests mock the database session. A live PostgreSQL integration run (e.g., `pytest --live-db`) would close the gap between mock-layer correctness and real migration + constraint behavior. This is acceptable for Capstone 1; a live-DB test pass is planned for Capstone 2 when the worker needs real row-level locking anyway.
- **`job_type` field:** the pre-build log listed `payload` + `idempotency_key` only in `JobCreate`. The implementation added `job_type` as a required field and enforced a regex. This is an intentional improvement over the pre-build spec and is correctly reflected in all tests and examples.
- **Status enum:** implementation uses `canceled` (one `l`); the pre-build log used `cancelled` (two `l`s). The code is consistent throughout — not a defect, noted for verifier awareness.
- **Idempotency constraint:** the unique DB constraint on `(workspace_id, idempotency_key)` is in the migration. The application-layer check in `create_job` short-circuits before insert, so a race between two concurrent identical requests could theoretically reach the DB constraint. This is acceptable at Capstone 1 scope; concurrent safety is a Capstone 4 concern.

---

## Final status

**PASS — Capstone 1 proof work complete.**

All proof artifacts written. No source code modified during the proof pass.

---

## Proof Work Fix Iteration 1 — 2026-06-06

**Reason:** Verifier James identified documentation errors in the original proof log.

**Corrections made (docs only — no source code or tests changed):**

1. **Test counts corrected.** Original log had wrong per-file counts (auth: 9→8, jobs: 16→17, transitions: 20→16). Full suite total remains 45. Table label changed from "Capstone 1 new total" to "Full suite total"; added note that Capstone 1-specific files (auth + jobs + transitions) total 41.
2. **"No source code was modified" clarified.** Rephrased to state explicitly that no source code was modified *during this proof/documentation pass*, and named the three files that were changed (docs/api_examples.md, README.md, this log).
3. **`docs/api_examples.md` POST create example fixed (attempt 1 — superseded).** The original piped to `python3 -m json.tool` then commented `# HTTP 201`, which was misleading because `json.tool` does not print the status line. Attempt 1 added `-w "\nHTTP %{http_code}\n"` before the pipe to `json.tool`, but this is still unrealistic: curl appends the status trailer after the JSON body, so `json.tool` receives non-JSON text and will error or silently drop it. See Fix Iteration 2 below.

**Files changed in this iteration:**
- `docs/implementation-logs/capstone-1/2026-06-06-claude-code-proof-work.md` (this file)
- `docs/api_examples.md`

---

## Proof Work Fix Iteration 2 — 2026-06-06

**Reason:** Verifier blocked on Fix Iteration 1: piping `curl -w "\nHTTP %{http_code}\n"` into `python3 -m json.tool` is unrealistic because the status trailer is non-JSON text appended after the body, which causes `json.tool` to error or silently discard it.

**Correction made (docs only — no source code or tests changed):**

- **`docs/api_examples.md` POST create example split into two commands.** The first command uses `curl -s … | python3 -m json.tool` (no `-w` flag) to pretty-print the JSON response body. The second command uses `curl -s -o /dev/null -w "%{http_code}"` with the same request body to check the HTTP status code independently. Expected status is shown clearly as `201` below the second command.

**Files changed in this iteration:**
- `docs/implementation-logs/capstone-1/2026-06-06-claude-code-proof-work.md` (this file)
- `docs/api_examples.md`
