# Capstone 4 -- Pre-Build Scope Log

- **Date:** 2026-06-07
- **Role:** Lead-Integrator / Pre-Build documentation
- **Release label:** v0.5-saas-hardening
- **Status:** In Progress -- scope defined, no implementation yet

---

## What was done

This document defines the scoped work for Capstone 4. No application code, tests, migrations,
schemas, services, or config changes were made. This is a docs-only scoping pass.

---

## Plan / Status Conflict Reconciliation

`docs/ReliableFlow_Build_Workflow.md` Capstone 4 lists:
- workspaces table, api_keys table, API-key auth, hashed API keys, workspace_id on major tables,
  tenant filtering, idempotency key support, unique constraint, audit_events table,
  rate-limit placeholder, `Authorization: Bearer rf_live_xxxxx` header format.

`docs/capstone_status.md` Capstone 4 lists:
- Idempotency hardening (atomic duplicate check, concurrency tests)
- Scheduler service (cron parsing, recurring job creation)

**Resolution:**

The existing codebase already contains workspaces, api_keys, SHA-256 key hashing, workspace_id
on jobs and webhooks, tenant filtering on all job/webhook queries, application-layer idempotency
check, and partial unique index on `(workspace_id, idempotency_key)`. These are **existing
baseline**, not new Capstone 4 deliverables.

The original workflow's scheduler item belongs to the revised Capstone 5 slot
(`docs/capstone_status.md` row 5: observability + debugging writeups). The workflow
doc's Capstone 5 listed scheduler; `capstone_status.md` row 4 listed it under Capstone 4.
After reconciliation: **scheduler is deferred out of Capstone 4** -- it is not present in
the existing codebase and adding it alongside hardening work would exceed the
"smallest problem-sized implementation" rule. Scheduler will be scoped at Capstone 5 start.

`audit_events` and rate-limit placeholder: **deferred to Capstone 5/6**. Reason: they are
observability/ops primitives that belong beside structured JSON logs and metrics (workflow
Capstone 6 / status row 5). Adding a bare placeholder table in Capstone 4 with no consumer
would be dead code.

---

## Existing Baseline (Not New Work)

The following were implemented in Capstones 1-3 and are treated as the hardened baseline:

| Item | Where |
|------|-------|
| `workspaces` ORM model + migration `0001` | `app/models/workspace.py` |
| `api_keys` ORM model + migration `0001` | `app/models/api_key.py` |
| SHA-256 key hashing; raw key shown once | `app/core/security.py` (or equivalent) |
| `X-Api-Key` header auth; 401 on missing/invalid/revoked | `app/api/deps.py` (or equivalent) |
| `workspace_id` FK on `jobs` | `app/models/job.py` |
| `workspace_id` FK on `webhook_endpoints`, `webhook_deliveries` | `app/models/webhook.py` |
| Tenant filter on all job queries | `app/api/routes/jobs.py` |
| Tenant filter on all webhook queries | `app/api/routes/webhook_endpoints.py`, `webhook_deliveries.py` |
| Application-layer idempotency check + partial unique index on `(workspace_id, idempotency_key)` | `app/api/routes/jobs.py`, migration `0001` |

---

## Auth Contract Note

The original workflow document specifies `Authorization: Bearer rf_live_xxxxx` as the API-key
header format. The existing codebase uses `X-Api-Key`. This is a **deliberate prior decision**
documented in the Capstone 1 lock notes.

**Capstone 4 will keep `X-Api-Key` for backward compatibility.** Protected-route and auth tests,
plus all docs and examples, use the `X-Api-Key` contract; not every one of the 117 tests is an
auth test. Changing the header would require updating all auth-dependent tests with no functional
gain at this stage.

Optional Bearer alias: **not added in Capstone 4.** If a future Core Build pass decides to add
`Authorization: Bearer` as an accepted alias, that is a Revision Work item for the capstone that
introduces it, not a Capstone 4 deliverable. No silent auth-contract change will be made without
explicit scoping.

---

## Capstone 4 Scoped Deliverables

### 1. Atomic idempotent job create (idempotency race hardening)

**Problem:** The existing idempotency check is application-layer (read-then-write). Under true
concurrent duplicate requests, both requests can pass the read check before either writes,
producing two rows and a uniqueness violation that surfaces as a 500 rather than a clean 200.

**Deliverable:** Replace the application-layer duplicate check with an atomic
`INSERT ... ON CONFLICT (workspace_id, idempotency_key) DO NOTHING` (or equivalent
`INSERT ... ON CONFLICT ... DO UPDATE` returning the existing row), so concurrent identical
requests always receive a 200 with the original job rather than a 500 or a spurious 201.

**Expected files changed:**
- `app/api/routes/jobs.py` -- job create handler
- `tests/test_jobs.py` or new `tests/test_idempotency.py` -- concurrency simulation tests

### 2. Explicit cross-workspace tenant isolation tests

**Problem:** Tenant filtering is implemented but not explicitly tested across job and webhook
routes. A workspace must not be able to read, modify, or delete resources belonging to another
workspace via any route.

**Deliverable:** A test module covering at minimum:
- `GET /api/v1/jobs` -- workspace A cannot see workspace B jobs
- `GET /api/v1/jobs/{job_id}` -- 404 (not 403) when job belongs to another workspace
- `POST /api/v1/jobs` -- job is created under the authenticated workspace only
- `GET /api/v1/webhook-endpoints` -- workspace A cannot see workspace B endpoints
- `GET /api/v1/webhook-deliveries` -- workspace A cannot see workspace B deliveries
- `PATCH/DELETE /api/v1/webhook-endpoints/{id}` -- 404 when endpoint belongs to another workspace

All assertions must use two distinct workspaces with separate API keys created in test fixtures.

**Expected files changed / added:**
- `tests/test_tenant_isolation.py` (new)

### 3. API-key behavior audit and docs clarity

**Problem:** Auth behavior (what happens on revoked keys, missing headers, and wrong format) is
tested but not documented in a discoverable place. The workflow doc specifies a different header
format than what is implemented.

**Deliverable:** A short `docs/api_key_auth.md` (or equivalent section in an existing doc)
describing: header name (`X-Api-Key`), actual generated format (`rfk_<64 hex chars>`), error
responses (401), rationale for not switching to Bearer, and note that Bearer alias is not
implemented. (The original workflow doc specified `Authorization: Bearer rf_live_xxxxx` -- that
is a divergent plan note; the implemented format is `rfk_...`.) No code changes required for
this item.

**Expected files changed / added:**
- `docs/api_key_auth.md` (new)

---

## Test Plan

| Test | Type | Pass criterion |
|------|------|----------------|
| `test_duplicate_idempotency_key_returns_same_job` | unit (mock DB) | Already passes at Capstone 1; must still pass |
| `test_idempotency_atomic_conflict_returns_200` | unit (simulate ON CONFLICT path) | New; must pass |
| `test_concurrent_idempotency_requests_no_500` | concurrency (asyncio.gather or threading) | New; both responses must be 200 or one 201 + one 200, never 500 |
| `test_workspace_a_cannot_see_workspace_b_jobs` | unit | New; 404 on cross-tenant access |
| `test_workspace_a_cannot_list_workspace_b_jobs` | unit | New; empty list or filtered list |
| `test_workspace_a_cannot_see_workspace_b_webhook_endpoints` | unit | New |
| `test_workspace_a_cannot_see_workspace_b_deliveries` | unit | New |
| `test_cross_workspace_patch_delete_returns_404` | unit | New |

All new tests must use mocked DB sessions (consistent with the existing test suite). No live-DB
requirement is introduced in Capstone 4.

---

## Proof Commands (Post-Implementation)

After Core Build is complete, the following commands must pass before any lock-gate:

```bash
git status --short
git diff --check
make lint
make test
uv lock --check
uv run alembic heads
```

`make test` count must be >= 117 + (number of new tests written). No regression from 117.

---

## Non-Goals for Capstone 4

- Scheduler / cron parsing / recurring job creation -- deferred to Capstone 5
- `audit_events` table -- deferred to Capstone 5/6
- Rate-limit endpoint or Redis rate-limit middleware -- deferred to Capstone 5/6
- `Authorization: Bearer` header alias -- deferred; not a Capstone 4 deliverable
- Live-DB integration tests -- deferred to Capstone 6
- `FOR UPDATE SKIP LOCKED` concurrency proof -- deferred to Capstone 6
- Admin dashboard -- deferred to Capstone 7
- Any observability (structured logs, request_id, metrics endpoint) -- deferred to Capstone 5/6

---

## Revision Work Candidates

Items to assess during Revision Work (not pre-committed, subject to test and review):

- `app/services/job_status.py` compatibility re-export (flagged as removable since Capstone 1) --
  remove only if no callers exist at lock time
- Error response shape for idempotency conflicts -- verify it is consistent with other 4xx shapes
- Tenant isolation 404 vs 403 policy -- confirm all routes return 404 (not 403) on cross-workspace
  access to avoid leaking existence information

---

## Known Deferrals Carried Forward

| Item | Deferred to |
|------|-------------|
| No live-DB integration test | Capstone 6 |
| `FOR UPDATE SKIP LOCKED` live concurrency proof | Capstone 6 |
| Migration DDL live verification | Capstone 6 |
| No async dispatcher poller wired | Capstone 5 or 6 |
| No dead-letter replay endpoint | Capstone 5 |
| Recovery does not charge attempt budget | Intentional; no change planned |
| `DEFAULT_HANDLERS` does not include `webhook.send` | Intentional per Capstone 3 scope |

---

## Files Inspected

- `docs/ReliableFlow_Build_Workflow.md`
- `docs/capstone_status.md`
- `README.md`

## Files Changed (this pass)

- `docs/implementation-logs/capstone-4/2026-06-07-capstone-4-start.md` (this file -- created)
- `docs/capstone_status.md` (Capstone 4 row updated to In Progress / Pre-Build scoped)
- `README.md` (current-state line and milestone row updated minimally)

## Verification Commands Run

- `git status --short` -- see below
- `git diff --check` -- see below
- `make lint` -- see below
- `make test` -- see below
- `uv lock --check` -- see below

## Successful Checks

- All checks to be recorded after running (see command results section at end)

## Failed Checks

- None anticipated for a docs-only pass

## Suspected Causes for Failures

- N/A

## Known Risks

- Atomic `ON CONFLICT` implementation requires verifying that SQLAlchemy async dialect supports
  the chosen upsert syntax against the version pinned in `pyproject.toml`. Must verify at
  Core Build time.
- Concurrency simulation tests in a mocked environment may not fully reproduce a real race;
  they will prove the code path handles the conflict response correctly but cannot substitute
  for a live-DB concurrency proof.

## Final Status

**Pre-Build scoping COMPLETE. No implementation done. Ready for Core Build assignment.**

---

## Fix Iteration 1 -- Documentation Accuracy Corrections (2026-06-07)

**What was corrected (docs only -- no source, tests, migrations, or configs changed):**

1. **Auth dependency path:** Corrected `app/core/deps.py` to `app/api/deps.py` in the Existing
   Baseline table. The actual file is `app/api/deps.py`.

2. **API key format:** Corrected the Capstone 4 deliverable 3 description from the inaccurate
   `rf_live_<hex>` format to the actual generated format `rfk_<64 hex chars>` (`rfk_...`).
   The `Authorization: Bearer rf_live_xxxxx` reference in the Plan/Status Conflict Reconciliation
   section is preserved as a deliberate divergent-plan note from the original workflow doc.

3. **Test-suite auth claim:** Replaced the overbroad statement "All 117 existing tests use
   `X-Api-Key`" with accurate wording: protected-route and auth tests, plus all docs and examples,
   use the `X-Api-Key` contract; not every one of the 117 tests is an auth test.

**Files changed:** `docs/implementation-logs/capstone-4/2026-06-07-capstone-4-start.md` only.
README.md and docs/capstone_status.md did not contain these inaccuracies and were left unchanged.

**Scoped deliverables and status for Capstone 4 are unchanged.**
