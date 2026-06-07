# Capstone 4 Lock-Gate Documentation Pass

- Date: 2026-06-07
- Role: Lock-gate documentation (docs only; no source/test/migration/config changes)
- Status: **LOCKED -- v0.5-saas-hardening (2026-06-07)**
- Release label: v0.5-saas-hardening (no git tag created or planned in this workflow)

---

## What Was Done

Wrote this lock log and updated README.md and docs/capstone_status.md to reflect:

- All prerequisite passes complete (see verifier chain below).
- Capstone 4 is LOCKED as v0.5-saas-hardening; final independent lock-gate passed (Mill PASS, 2026-06-07).
- No source, test, migration, config, pyproject, or uv.lock files were touched in this pass.

---

## Scope Delivered (Capstone 4)

1. **IntegrityError idempotency recovery** -- `app/api/routes/jobs.py`: `POST /api/v1/jobs`
   wraps the DB commit in an `IntegrityError` catch against the existing partial unique index
   `(workspace_id, idempotency_key)`. On conflict: rollback, tenant-scoped re-fetch, return 200.
   Concurrent duplicate requests never return 500. Application-layer pre-check retained for the
   common non-concurrent case. No `INSERT ... ON CONFLICT` implementation; recovery is
   application-layer only.

2. **2 idempotency race tests** -- added to `tests/test_jobs.py`: verify the IntegrityError
   recovery path via mocked DB sessions (one test for the conflict branch, one confirming the
   200 re-fetch response).

3. **11 tenant isolation tests** -- `tests/test_tenant_isolation.py` (new file): asserts that
   all job and webhook routes filter by `workspace_id` in WHERE clauses and that cross-workspace
   access returns 404 or empty results. Tests use mocked sessions only; no live two-workspace
   proof.

4. **API-key auth docs** -- `docs/api_key_auth.md` (new file): documents the `X-Api-Key`
   header contract, SHA-256 hashed storage, `api_keys.is_revoked` flag behavior, 401 error
   cases, and the rationale for not adding a `Authorization: Bearer` alias in this capstone.

5. **Portfolio docs** -- `docs/architecture.md`, `docs/api_examples.md`, `README.md`
   (portfolio sections) updated with Capstone 4 highlights; all caveats stated honestly.

6. **13 new tests; 130 total** -- 2 idempotency + 11 tenant isolation added to the 117-test
   Capstone 3 baseline.

No new migration was added; the partial unique index on `(workspace_id, idempotency_key)` was
already created in migration `0001`.

---

## Files Changed or Inspected (Capstone 4 total, all passes)

- `app/api/routes/jobs.py` -- IntegrityError recovery added to `create_job`
- `tests/test_jobs.py` -- 2 idempotency race tests added
- `tests/test_tenant_isolation.py` -- new file, 11 tenant isolation tests
- `docs/api_key_auth.md` -- new file
- `docs/architecture.md` -- updated
- `docs/api_examples.md` -- updated
- `README.md` -- updated (portfolio section, test count, caveats)
- `docs/capstone_status.md` -- updated (Capstone 4 notes, this pass)
- `docs/implementation-logs/capstone-4/` -- all implementation and verification logs

---

## Verifier Chain

| Pass | Verifier | Outcome | Notes |
|------|----------|---------|-------|
| Pre-Build scope review | Avicenna | PASS | Scope confirmed, no issues |
| Core Build verification (fix iteration 1) | Gauss | FAIL | Identified defects; fix applied |
| Core Build verification (fix iteration 2) | Sagan | FAIL | Identified residual defects; fix applied |
| Core Build verification (fix iteration 3) | Parfit | PASS | All checks passed |
| Proof Work verification (fix iteration 1) | Singer | FAIL | Identified defects; fix applied |
| Proof Work verification (fix iteration 2) | Chandrasekhar | FAIL | Identified residual defects; fix applied |
| Proof Work verification (fix iteration 3) | Hypatia | PASS | All checks passed |
| Pre-Revision Summary verification | Harvey | PASS | Summary accurate |
| Revision Work verification | Dewey | PASS | All checks passed |
| Portfolio Work verification (fix iteration 1) | Locke | FAIL | Identified defects; fix applied |
| Portfolio Work verification (fix iteration 2) | Boole | FAIL | Identified residual defects; fix applied |
| Portfolio Work verification (fix iteration 3) | Peirce | PASS | All checks passed |
| Final independent lock-gate | Mill | PASS | All command-gate checks passed; Capstone 4 locked |

---

## Lock-Gate Command Gate

The final independent verifier must run all of the following and confirm all PASS:

```bash
git diff --cached --check
git diff --check
make lint
make test
uv lock --check
uv run alembic heads
uv run alembic upgrade head --sql
uv run pytest tests/test_jobs.py tests/test_tenant_isolation.py
```

Expected outcomes:

| Command | Expected |
|---------|----------|
| `git diff --cached --check` | exit 0, no whitespace errors |
| `git diff --check` | exit 0, no whitespace errors |
| `make lint` | `All checks passed!` |
| `make test` | 130 passed |
| `uv lock --check` | lock file consistent |
| `uv run alembic heads` | single head `0003` |
| `uv run alembic upgrade head --sql` | offline DDL for all tables through `0003`; no schema changes since Capstone 3 |
| `uv run pytest tests/test_jobs.py tests/test_tenant_isolation.py` | 31 passed (20 job + 11 tenant) |

---

## Command Results (this pass, 2026-06-07)

| Command | Result |
|---------|--------|
| `git diff --cached --check` | PASS -- exit 0 |
| `git diff --check` | PASS -- exit 0 |
| `make lint` | PASS -- `All checks passed!` |
| `make test` | PASS -- 130 passed |
| `uv lock --check` | PASS -- lock file consistent |
| `uv run alembic heads` | PASS -- single head `0003` |
| `uv run alembic upgrade head --sql` | PASS -- offline DDL for all tables through `0003` |
| `uv run pytest tests/test_jobs.py tests/test_tenant_isolation.py` | PASS -- 31 passed (20 job + 11 tenant) |

---

## Successful Checks

- All 130 tests pass.
- Lint clean.
- Lock file consistent.
- Alembic single head `0003`; offline DDL complete through `0003`.
- Targeted 31-test subset (20 job + 11 tenant isolation) passes independently.
- No whitespace errors in staged or unstaged diffs.
- No source, test, migration, config, pyproject, or uv.lock files touched in this docs pass.

---

## Failed Checks

None in this pass.

---

## Caveats (Non-blocking)

- **Mocked DB only.** IntegrityError recovery path is exercised via mocked DB sessions;
  no live-DB concurrent request proof. Live-DB concurrency proof deferred to Capstone 6.
- **No live tenant proof.** Tenant isolation tests verify query shape and route behavior
  via mocked sessions; no live two-workspace proof with a running PostgreSQL instance.
- **No `ON CONFLICT` implementation.** Recovery is application-layer only (rollback +
  re-fetch). `INSERT ... ON CONFLICT DO NOTHING` was considered in Pre-Build but not
  implemented.
- **No Bearer alias.** `Authorization: Bearer` is documented as a deliberate non-addition
  in this capstone; `X-Api-Key` is the only supported auth header.
- **No scheduler, audit events, or rate-limit middleware.** Deferred to Capstone 5/6.
- **No new migration.** Partial unique index on `(workspace_id, idempotency_key)` was
  created in migration `0001`; Capstone 4 adds no DDL changes.
- **No git tag.** Release label v0.5-saas-hardening exists in documentation only; no
  `git tag` has been created and none is planned in this workflow. This project uses a
  lock commit boundary, not verified git tags.
- **LOCKED.** Capstone 4 is LOCKED as v0.5-saas-hardening (2026-06-07). Final independent
  lock-gate passed (Mill PASS). Lock commit boundary only; no git tag was created or should
  be created in this workflow.

---

## Known Risks

- The IntegrityError catch in `jobs.py` does not inspect SQLSTATE or the `UniqueViolation`
  subtype. Recovery (rollback + tenant-scoped re-fetch) runs for any IntegrityError when an
  idempotency_key is present; no-key IntegrityErrors re-raise immediately. If the re-fetch
  returns no row, a 500 is returned as currently implemented. This path is only proven
  correct under mocked conditions; unexpected error shapes from a live DB could surface
  in integration testing.
- Tenant isolation test coverage is limited to the 11 routes covered; any new routes added
  in future capstones must add corresponding isolation tests.

---

## Final Lock-Gate Result

Final independent lock-gate: Mill PASS (2026-06-07). All command-gate checks passed.
Capstone 4 is LOCKED as v0.5-saas-hardening. No git tag was created; v0.5-saas-hardening
is a release label / lock commit boundary only.

---

## Fix Iteration 1 (2026-06-07)

**Correction applied by Lead/Integrator.**

The original "Remaining Step" section incorrectly stated that after final lock-gate PASS
a git tag `v0.5-saas-hardening` should be created. This contradicted the project workflow
(release label / lock commit boundary only; no verified git tags unless explicitly
requested) and also contradicted the "No git tag" caveat written earlier in this same
document.

**Changes made (docs only; no source/test/migration/config touched):**

- "No git tag" caveat in Caveats section: clarified that no git tag is planned in this
  workflow and that the project uses a lock commit boundary, not verified git tags.
- "Not locked" caveat: reworded to say the lock step is a lock commit; removed the
  erroneous "and tag" phrase.
- "Remaining Step" section: removed the instruction to create `git tag v0.5-saas-hardening`;
  replaced with: after final independent lock-gate PASS, docs should be attributed to the
  passing verifier and a lock commit should be made; no git tag should be created.

**Files changed:** `docs/implementation-logs/capstone-4/2026-06-07-capstone-4-lock.md` only.

**Status after fix:** Lock-doc candidate / final independent lock-gate PENDING. Not locked.

---

## Fix Iteration 2 (2026-06-07)

**Verifier: Goodall — FAIL**

Goodall identified an accuracy mismatch between the comment in `app/api/routes/jobs.py` and
the Known Risks section of this log:

- The comment said "all other IntegrityErrors (foreign key violations, etc.) must propagate",
  implying SQLSTATE / UniqueViolation discrimination. The code does not inspect subtype at all.
- The Known Risks entry said "re-raises non-UniqueViolation errors", which was similarly
  inaccurate.

**Correction applied:**

1. `app/api/routes/jobs.py` comment updated: recovery is now described as gated solely by
   idempotency_key presence; no-key IntegrityError re-raises; with a key, rollback and
   tenant-scoped re-fetch run regardless of IntegrityError subtype. SQLSTATE / UniqueViolation
   is explicitly noted as not inspected.

2. Known Risks in this log updated: removed the "non-UniqueViolation" claim; replaced with
   accurate description (no SQLSTATE inspection; recovery runs for any IntegrityError with a
   key present; no-key re-raises; re-fetch failure returns 500).

No source logic was changed. No other docs contained the inaccurate UniqueViolation /
SQLSTATE / non-UniqueViolation wording.

**Files changed:**

- `app/api/routes/jobs.py` -- comment only
- `docs/implementation-logs/capstone-4/2026-06-07-capstone-4-lock.md` -- Known Risks + this note

**Status after fix:** Lock-doc candidate / final independent lock-gate PENDING. Not locked.

---

## Final Attribution (2026-06-07)

**Final independent lock-gate verifier: Mill -- PASS**

Mill ran the full command gate and returned PASS on all checks. Capstone 4 is hereby locked
as v0.5-saas-hardening on 2026-06-07.

**Historical verifier notes:**

- Goodall: FAIL (Fix Iteration 2 applied -- IntegrityError wording accuracy fix in
  `app/api/routes/jobs.py` comment and Known Risks section; no source logic changed).
  Goodall FAIL is preserved as historical record.
- Peirce: PASS (Portfolio Work verification, fix iteration 3) -- Portfolio Work pass only;
  not the final lock-gate verifier.
- Mill: PASS -- final independent lock-gate verifier. All command-gate checks passed.

**This docs-only attribution pass (2026-06-07):**

- Updated `README.md`: Capstone 4 status from lock-doc candidate / pending to LOCKED
  (v0.5-saas-hardening); milestones table row updated; caveats block updated.
- Updated `docs/capstone_status.md`: Capstone 4 table row and notes section from
  lock-doc candidate / PENDING to LOCKED; lock date and Mill PASS attribution added.
- Updated `docs/implementation-logs/capstone-4/2026-06-07-capstone-4-lock.md`:
  status header, verifier chain table, "LOCKED" caveat, and "Final Lock-Gate Result"
  section updated to reflect Mill PASS and locked state; this attribution section appended.
- No source, test, migration, config, pyproject, or uv.lock files touched.
- No git tag created; no git tag should be created.

**Preserved caveats (non-blocking, carry forward):**

- Mocked DB only; no live-DB concurrency proof.
- No live tenant proof; tenant isolation tests via mocked sessions only.
- No `ON CONFLICT` implementation.
- No Bearer alias; `X-Api-Key` only.
- No scheduler, audit events, or rate-limit middleware.
- No new migration; api_keys.is_revoked behavior documented; X-Api-Key is the auth header.
- IntegrityError recovery gated by idempotency_key presence; no SQLSTATE/UniqueViolation
  subtype inspection.

**Final status: LOCKED -- v0.5-saas-hardening (2026-06-07), Mill PASS.**

---

## Post-Attribution Fix Iteration 1 (2026-06-07)

**Verifier: Einstein -- FAIL**

Einstein identified two consistency defects in the current-state portion of this lock log:

1. The "What Was Done" section still contained `Capstone 4 is NOT locked yet; final independent
   lock-gate remains outstanding.` -- contradicting the Mill PASS / LOCKED attribution recorded
   later in the same document.
2. The release-label header line read `no git tag created or pending` -- the word "pending"
   implied an outstanding action, contradicting the documented project workflow (lock commit
   boundary only; no git tag is planned).

**Corrections applied (docs only; no source/test/migration/config touched):**

- "What Was Done" bullet: replaced `NOT locked yet; final independent lock-gate remains
  outstanding.` with `LOCKED as v0.5-saas-hardening; final independent lock-gate passed
  (Mill PASS, 2026-06-07).`
- Release-label header: replaced `no git tag created or pending` with
  `no git tag created or planned in this workflow`.
- `docs/capstone_status.md` Portfolio Work caveats bullet: stale `NOT locked; final lock-gate
  remains.` replaced with LOCKED / Mill PASS wording and a note that the bullet recorded
  state at time of Portfolio Work pass.

**Files changed:** `docs/implementation-logs/capstone-4/2026-06-07-capstone-4-lock.md`,
`docs/capstone_status.md`.

**Status after fix: LOCKED -- v0.5-saas-hardening (2026-06-07), Mill PASS. No source,
test, migration, config, pyproject, or uv.lock files touched.**
