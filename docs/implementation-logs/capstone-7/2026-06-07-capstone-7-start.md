# Capstone 7 Start Log

- Date: 2026-06-07
- Role: Planning / Start Log (Claude Code)
- Status: IN PROGRESS -- start log written; no implementation work begun

---

## 1. Goal and Deliverable Label

**Goal:** Add a minimal admin dashboard UI that makes the backend easy to understand and demo,
then apply final portfolio polish.

**Deliverable label:** v1.0-portfolio-release

This capstone is optional because ReliableFlow is primarily a backend project. A simple dashboard
helps recruiters and reviewers understand the system at a glance without requiring them to read
curl commands or Swagger docs.

---

## 2. Backend Baseline from Capstone 6

- Release label: v0.7-production-ready-backend (locked 2026-06-07; no git tag)
- Commit: 5ecf4d8 (feat: lock reliableflow capstone 6 production backend)
- 204 tests; 91% coverage
- Backend services: FastAPI API, Python worker, Python scheduler, mock webhook receiver
- All backend services containerized via Docker Compose
- GitHub Actions CI with three jobs: test (lint + format-check + migrations + test+coverage),
  migration-check, docker-build
- API endpoints: 23 routes across jobs, webhook endpoints, deliveries, dead-letter, schedules,
  metrics, health
- Auth: X-Api-Key header; SHA-256 hashed keys; workspace-scoped tenant isolation
- Structured JSON logging with req_-prefixed request IDs (secrets.token_hex)
- GET /api/v1/metrics/summary endpoint for queue and delivery counts
- Debugging writeups in docs/debugging/
- Architecture diagram in docs/architecture.md
- Known caveats at baseline: mocked/faked DB sessions in tests; no live-DB or live-HTTP proof;
  FOR UPDATE SKIP LOCKED verified via compiled SQL only; no async dispatch poller; no exactly-once
  guarantee; actor_id=None for replay audit events; Dockerfile single-stage/root user

**No frontend package exists in the repo.** There is no frontend/ directory. Capstone 7 will
introduce the first frontend code.

---

## 3. Proposed Dashboard Stack

| Layer | Choice | Notes |
|---|---|---|
| Scaffold | Vite | Fast HMR, minimal config, native ESM |
| Language | TypeScript | Type safety for API responses; required |
| UI framework | React 18 | Well-known; pairs naturally with Vite |
| Styling | Tailwind CSS | Utility-first; minimal bundle; no component library required |
| Data fetching | TanStack Query v5 | Caching, loading/error states, background refetch |
| HTTP client | fetch / axios | Configurable base URL; API key header injection |
| Smoke tests | Playwright | Browser-level smoke tests for dashboard loads and key interactions |
| Dev server | Vite dev server (default port 5173) | Proxies /api calls to backend |

**Root directory for the dashboard:** `frontend/admin/`

The dashboard is a standalone SPA in `frontend/admin/`. It is not a Next.js app and does not
require server-side rendering. It communicates with the existing FastAPI backend via the REST API
defined in Capstones 1-6.

---

## 4. Minimum Core Build Scope

The Core Build for Capstone 7 is scoped to these deliverables. No feature work beyond this list
is permitted in Core Build.

### 4a. Directory and scaffold

- `frontend/admin/` -- Vite + React + TypeScript project scaffolded with `npm create vite@latest`
  or equivalent
- `frontend/admin/src/` structure: `api/`, `components/`, `pages/`, `hooks/`, and `App.tsx`
- Tailwind CSS configured
- TanStack Query provider wired at root

### 4b. API client

- `frontend/admin/src/api/client.ts` -- configurable base URL (default `http://localhost:8000`)
  and API key header (`X-Api-Key`)
- Configuration source: environment variable (`VITE_API_BASE_URL`, `VITE_API_KEY`) with
  fallback to localStorage entry for the API key so a reviewer can enter their key without
  rebuilding
- Mock / demo fallback: if `VITE_API_KEY` is not set and no localStorage key is found, the
  dashboard may render static mock data so the UI is still demonstrable without a live backend

### 4c. Pages

| Page | Route | Key content |
|---|---|---|
| Queue Overview | `/` | Counts of jobs by status; webhook delivery summary; sourced from `GET /api/v1/metrics/summary` |
| Jobs List | `/jobs` | Paginated/scrollable list of jobs with status badges; filters by status |
| Job Detail | `/jobs/:id` | Job fields + attempt history from `GET /api/v1/jobs/:id` |
| Webhook Endpoints | `/webhook-endpoints` | List from `GET /api/v1/webhook-endpoints` |
| Deliveries | `/deliveries` | Delivery list with status from `GET /api/v1/webhook-deliveries` |
| Dead-Letter | `/dead-letter` | Dead-letter jobs and webhooks; replay buttons calling replay endpoints |
| Schedules | `/schedules` | Schedule list from `GET /api/v1/schedules` |

### 4d. API key entry

- A settings panel or header input that lets a reviewer paste an API key at runtime; stored in
  localStorage; no full auth/session system

### 4e. Mock / demo data

- Static JSON fixtures allowed for each page so the UI renders without a live backend
- Mock mode is triggered when the API key is absent; a banner must indicate mock mode
- Mock data must accurately reflect the real API response shapes from the backend

---

## 5. Explicit Out-of-Scope List

The following are explicitly out of scope for Capstone 7 and must not be implemented:

- Complex charts or graphing libraries (Chart.js, Recharts, D3, etc.)
- Cloud deployment (AWS, GCP, Azure, Fly.io, Render, etc.)
- Kubernetes or any orchestration beyond Docker Compose
- Advanced OpenTelemetry collector, tracing, or APM integration
- Complex RBAC UI (role/permission management screens)
- Real authentication / session management (OAuth, JWT login screen, session cookies)
- Email or notification integrations
- Payment or billing UI
- Multi-tenant workspace switcher
- Dark mode or theme switcher (unless trivially free from Tailwind)
- End-to-end test coverage beyond Playwright smoke tests

These belong in `Future / Not Now` per the project workflow doc.

---

## 6. Done Criteria and Work Buckets

### Core Build -- done criteria

- [ ] `frontend/admin/` directory exists and the dev server starts with `npm run dev`
- [ ] All seven pages render without crashing (mock data is acceptable)
- [ ] API client sends `X-Api-Key` header and reads base URL from config
- [ ] Mock mode banner appears when no API key is configured
- [ ] `npm run build` produces a static build without TypeScript errors
- [ ] Vite dev proxy forwards `/api` requests to `http://localhost:8000`
- [ ] TanStack Query wired; loading and error states displayed on each page

### Proof Work -- expectations

- [ ] Playwright smoke tests: dashboard loads, job list renders, job detail shows attempt history,
  replay button on dead-letter page exists and calls the correct API endpoint
- [ ] `npm run test` (Playwright) passes in a headless browser (Chromium)
- [ ] Screenshots of each page captured and saved to `docs/screenshots/`
- [ ] Demo GIF or short video of the queue overview + dead-letter replay flow (optional but
  preferred for portfolio)
- [ ] Live end-to-end demo: backend up via `docker compose up`, seed data loaded, dashboard
  connected with a real API key showing real data

### Revision Work -- checklist

- [ ] Review API client error handling: 401 and 404 responses should show a clear message, not crash
- [ ] Review page layout on a narrow viewport (768px); no horizontal overflow
- [ ] Remove any TODO or placeholder text visible in the UI
- [ ] Confirm mock mode banner is obvious and not confused with a real data state
- [ ] Confirm all API URL paths match actual backend routes (no stale route references)
- [ ] Update `README.md` dashboard section with startup instructions and screenshot links

### Portfolio Work -- artifacts

- [ ] `docs/screenshots/` -- one screenshot per page (PNG, descriptive filename)
- [ ] `README.md` -- new "Admin Dashboard" section: stack, startup instructions, screenshot,
  link to `frontend/admin/`
- [ ] `docs/architecture.md` -- add frontend/admin entry to the service table and system diagram
- [ ] `docs/portfolio_resume_bullets.md` -- add Capstone 7 bullet
- [ ] Optionally: short demo GIF in `docs/screenshots/demo.gif`
- [ ] Tag `v1.0-portfolio-release` once all lock-gate criteria are met

---

## 7. Verification Plan and Risks / Caveats

### Verification plan

Each work bucket follows the same pattern as earlier capstones:

1. Claude Code implements the bucket.
2. An independent verification subagent reviews: runs `npm run build`, `npm run test` (Playwright),
   checks TypeScript errors, confirms mock data shapes match backend schemas, and checks that no
   out-of-scope features were introduced.
3. Both logs (implementation + verification) must exist before the bucket is accepted.

Final lock-gate checklist:

```text
npm run build              -- no TypeScript errors; clean Vite output
npm run test               -- Playwright smoke tests pass headless
make test                  -- backend 204 tests still pass (no backend regressions)
make lint                  -- backend linting still passes
API route audit            -- every dashboard API call maps to a real backend route
Mock data shape audit      -- mock fixtures match Pydantic response schemas
Screenshot review          -- one screenshot per page present in docs/screenshots/
README dashboard section   -- startup instructions accurate and complete
```

### Risks and caveats

- **No frontend in the repo at this point.** Scaffolding Vite + TypeScript is the first step.
  If the scaffold command fails or produces an unexpected layout, pause and clarify before
  proceeding.
- **API key security.** The API key in localStorage is a demo-only pattern. The start log must
  note clearly that this is not a production auth pattern. Do not add `VITE_API_KEY` to
  `.env.example` without a comment saying it is for local demo only.
- **Mock data drift.** If backend response schemas change between now and Capstone 7 Core Build,
  mock fixtures must be updated to match. The audit in the verification plan catches this.
- **Playwright in CI.** The existing GitHub Actions CI (`ci.yml`) does not include a frontend
  test job. Adding one is in scope for Capstone 7 Portfolio Work, but only if it does not
  break the existing three CI jobs. If adding the frontend CI job proves difficult, defer it
  and note the gap honestly in the lock log.
- **No git tag exists for v0.7.** The Capstone 6 backend is locked by commit boundary only.
  A `v1.0-portfolio-release` tag will be the first git tag in this repo. Tag only after the
  full lock-gate passes.
- **Tailwind vs Material UI.** The BUILDING_PLAN.md mentions both Tailwind and Material UI as
  options. This start log selects Tailwind CSS as the default because it has no component
  library dependency. If the Core Build implementer chooses Material UI instead, they must
  update this start log and note the reason before proceeding.

---

## 8. Role Ledger (Capstone 7)

| Phase | Role | Agent / Person | Status |
|---|---|---|---|
| Planning / Start Log | Claude Code | Claude Code (this log) | COMPLETE |
| Core Build | Implementer | pending | pending |
| Core Build verification | Independent verifier | pending | pending |
| Proof Work | Implementer | pending | pending |
| Proof Work verification | Independent verifier | pending | pending |
| Pre-Revision Summary | Independent verifier | pending | pending |
| Revision Work | Implementer | pending | pending |
| Revision Work verification | Independent verifier | pending | pending |
| Portfolio Work | Implementer | pending | pending |
| Portfolio Work verification | Independent verifier | pending | pending |
| Lock Gate | Independent verifier | pending | pending |

No work step is considered complete until both the implementation log and the independent
verification log exist and the Lead/Integrator has read both.
