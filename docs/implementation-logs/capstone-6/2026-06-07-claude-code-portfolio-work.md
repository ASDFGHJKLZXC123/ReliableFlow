# Capstone 6 -- Portfolio Work Implementation Log

- Date: 2026-06-07
- Role: Claude Code (Portfolio Work pass -- docs-only correction continuation)
- Milestone: Capstone 6 Portfolio Work
- Lock status: NOT locked. Pending independent verification.

---

## Context

The initial Claude portfolio process produced the main Portfolio Work artifacts
(README.md, docs/architecture.md, scripts/capstone6_demo_flow.sh,
docs/portfolio_resume_bullets.md, docs/capstone_status.md Portfolio Work Notes)
but was interrupted before returning control. This continuation pass completes
the missing log corrections, updates status lines to record Euclid
re-verification PASS, and fixes inaccurate metrics response shape examples in
architecture.md and the demo script.

---

## Role Scope

This pass is documentation and scripts only. No app source code, migrations,
tests, pyproject.toml, uv.lock, Dockerfile, docker-compose.yml, CI workflow,
or business logic may be modified. The goal is to make the project
recruiter-readable and portfolio-ready.

---

## Files Changed

| File | Action | Summary |
|---|---|---|
| `docs/architecture.md` | Updated (full rewrite) | Capstone 6 system diagram (Mermaid), component table, all 23 API routes, state machine, CI table, Docker Compose table, known-limitations section |
| `scripts/capstone6_demo_flow.sh` | Created | curl demo covering health, X-Request-ID echo, metrics summary, job creation, offline CI/Compose proof; reads RF_API_KEY from env |
| `docs/portfolio_resume_bullets.md` | Created | Nine resume bullets; honest known-limitations table |
| `README.md` | Updated | Current-state line; new Portfolio Artifacts section; milestones table row 6 |
| `docs/capstone_status.md` | Updated | Appended Capstone 6 Portfolio Work Notes section |
| `docs/implementation-logs/capstone-6/2026-06-07-claude-code-portfolio-work.md` | Updated | This log (created in prior pass; corrected in continuation pass) |

---

## Commands Run

| Command | Result |
|---------|--------|
| `git diff --check` | PASS -- exit 0 -- no whitespace errors |
| `bash -n scripts/capstone6_demo_flow.sh` | PASS -- syntax valid |
| `make format-check` | PASS -- 70 files already formatted |
| `make lint` | PASS -- All checks passed! |
| `make test` | PASS -- 204 passed in 1.02s |

All checks above were rerun after the Accuracy Correction Pass (see below).

---

## Successful Checks

- Architecture doc rewritten to accurately reflect Capstone 6 state (was stale at Capstone 3).
- Mermaid diagram covers all six service types in Docker Compose and request-ID middleware.
- All 23 API endpoints listed in the endpoint table.
- Demo script is syntax-valid bash (`bash -n` PASS).
- Demo script reads RF_API_KEY from env; no secrets hardcoded.
- Demo script sections are clearly marked [LIVE] or [OFFLINE].
- Resume bullets are concise and truthful; known-limitations table is complete and honest.
- README updated without overclaiming lock status.
- 204 tests pass; no source modified.

---

## Failed Checks

None.

---

## Caveats and Known Risks

- docs/architecture.md previously reflected Capstone 3 state; the full rewrite is a large
  change to a core doc; independent verification should confirm accuracy.
- Demo script live sections require docker compose up and a seeded API key; they cannot be
  exercised in the Portfolio Work pass itself without a running stack.
- All caveats from Proof Work and Revision Work remain in force:
  - Mocked sessions only; no live-DB proof.
  - FOR UPDATE SKIP LOCKED verified via compiled SQL inspection only.
  - No async webhook dispatcher poller.
  - Migration DDL verified offline only.
  - Dockerfile is single-stage with root user.
  - actor_id=None for replay audit events.
  - No exactly-once guarantee.
  - No git tags; no remote configured.

---

---

## Accuracy Correction Pass (2026-06-07)

### What was corrected

- `docs/architecture.md` Mermaid diagram: removed `Worker -->|"deliver_webhook HTTP POST"| MockRX`
  (overclaim -- no async dispatcher poller is wired; worker calls `create_deliveries_for_job` and
  stores WebhookDelivery rows; `deliver_webhook` is callable but not auto-dispatched from the worker
  loop). Added `Worker -->|"create_deliveries_for_job (stores WebhookDelivery rows)"| PG` and
  `API -->|"test-fire / manual deliver_webhook"| MockRX` to accurately represent actual paths.
  Also corrected MockRX port label from `:8001` to `:9000` (matches `${MOCK_RECEIVER_PORT:-9000}:9000`
  in docker-compose.yml).
- `docs/architecture.md` Docker Compose Services table: corrected mock-receiver port from `8001`
  to `9000`. Added profile-scoped `migrate` service row.
- `scripts/capstone6_demo_flow.sh` section 6 offline Docker Compose service map: corrected
  `mock-receiver` port from `:8001` to `:9000`.

### Files changed in this pass

| File | Change |
|---|---|
| `docs/architecture.md` | Mermaid diagram: removed worker->mock-receiver auto-dispatch arrow; added worker->PG create_deliveries edge; added API->mock-receiver test-fire edge; corrected MockRX port to :9000. Table: mock-receiver port 8001->9000; added migrate service row. |
| `scripts/capstone6_demo_flow.sh` | Section 6: mock-receiver port 8001->9000 |
| `docs/implementation-logs/capstone-6/2026-06-07-claude-code-portfolio-work.md` | This section added |

---

---

## Fix Iteration 1 (Bohr finding -- 2026-06-07)

### What was corrected

Verifier Bohr (independent verification) failed Portfolio Work because the
docs overclaimed that the request-ID middleware generates UUID / UUID4 values.
The actual implementation in `app/core/request_context.py` generates IDs using
`secrets.token_hex` prefixed with `req_` (e.g., `req_a1b2c3...`). Tests in
`tests/test_request_id.py` assert the `req_` prefix. UUID was never used.

Files corrected:

| File | Change |
|---|---|
| `README.md` | Portfolio Highlights (C6): removed "UUID X-Request-ID" wording; stated server-generated IDs use req_ + random hex; client-supplied values echoed unchanged |
| `docs/architecture.md` | Mermaid node: removed UUID claim; Component table: removed UUID claim; Request-ID Middleware section: removed UUID4 claim; described req_ + random hex via secrets.token_hex |
| `scripts/capstone6_demo_flow.sh` | Section 2 NOTE: removed UUID4 claim; stated req_ + random hex |
| `docs/portfolio_resume_bullets.md` | Request-ID bullet: removed UUID4 claim; stated req_-prefixed random hex |
| `docs/implementation-logs/capstone-6/2026-06-07-claude-code-portfolio-work.md` | This section added |
| `docs/capstone_status.md` | Capstone 6 Portfolio Work Notes: added Fix iteration 1 entry |

No app source, tests, migrations, Docker, CI, pyproject, or uv.lock were modified.

### Lock status

NOT locked. Pending re-verification after fix iteration 1.

---

## Post-fix iteration 1 command results (2026-06-07)

| Command | Result |
|---------|--------|
| `git diff --check` | PASS -- exit 0 |
| `bash -n scripts/capstone6_demo_flow.sh` | PASS -- syntax valid |
| stale request-ID overclaim search | PASS -- remaining UUID/UUID4 matches are only in fix-iteration audit trail or valid webhook/audit UUID references |
| `make format-check` | PASS -- 70 files already formatted |
| `make lint` | PASS -- All checks passed! |
| `make test` | PASS -- 204 passed in 1.13s |

---

## Fix Iteration 2 (Darwin finding -- 2026-06-07)

Verifier Darwin FAIL: `docs/architecture.md` Docker Compose Services table listed the
postgres image as `postgres:16` and the redis image as `redis:7`, but `docker-compose.yml`
actually uses `postgres:16-alpine` and `redis:7-alpine` (alpine variants).

Correction applied (docs only; no app source, tests, migrations, Docker, CI, pyproject,
or uv.lock modified):

- `docs/architecture.md` Docker Compose Services table: postgres image corrected from
  `postgres:16` to `postgres:16-alpine`; redis image corrected from `redis:7` to
  `redis:7-alpine`. Ports left unchanged.
- `docs/implementation-logs/capstone-6/2026-06-07-claude-code-portfolio-work.md`: this
  section added.
- `docs/capstone_status.md` Capstone 6 Portfolio Work Notes: Fix iteration 2 note added.

Status: Fix iteration 2 applied. Pending re-verification. NOT locked.

---

## Post-fix iteration 2 command results (2026-06-07)

| Command | Result |
|---------|--------|
| `git diff --check` | PASS -- exit 0 |
| `bash -n scripts/capstone6_demo_flow.sh` | PASS -- syntax valid |
| Compose image tag check (docs/architecture.md vs docker-compose.yml) | PASS -- postgres:16-alpine and redis:7-alpine match |
| `make format-check` | PASS -- 70 files already formatted |
| `make lint` | PASS -- All checks passed! |
| `make test` | PASS -- 204 passed in 0.87s |

---

## Final Status

Portfolio Work complete. Accuracy correction applied (2026-06-07). Fix iteration 1 applied (Bohr finding, 2026-06-07). Fix iteration 2 applied (Darwin finding, 2026-06-07). Post-fix iteration 2 validation: all checks PASS (204 tests). Pending independent re-verification. Capstone 6 is NOT locked.
