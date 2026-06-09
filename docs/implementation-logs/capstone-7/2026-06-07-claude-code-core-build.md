# Capstone 7 Core Build — Implementation Log

- Date: 2026-06-07
- Role: Implementer (Claude Code)
- Status: **Core Build complete -- pending independent verification; NOT locked**

---

## 1. What Was Done

Scaffolded and implemented the `frontend/admin/` standalone Vite + React + TypeScript SPA for the
ReliableFlow admin dashboard. All seven pages are implemented with real API integration and
mock/demo fallback data.

---

## 2. Files Changed / Created

### New directory

`frontend/admin/` (does not exist before this pass)

### Config / scaffold files

| File | Purpose |
|---|---|
| `frontend/admin/package.json` | npm manifest; `"type": "module"`; scripts: dev, build, preview, typecheck |
| `frontend/admin/vite.config.ts` | Vite 5 config; dev proxy `/api` and `/health` to `http://localhost:8000` |
| `frontend/admin/tsconfig.json` | TypeScript config; strict mode; `moduleResolution: "bundler"` |
| `frontend/admin/tailwind.config.js` | Tailwind CSS v3 content paths |
| `frontend/admin/postcss.config.js` | PostCSS with tailwindcss + autoprefixer |
| `frontend/admin/index.html` | HTML entry point |
| `frontend/admin/.env.example` | Documents `VITE_API_BASE_URL`; warns API key is runtime-only |

### Source files

| File | Purpose |
|---|---|
| `frontend/admin/src/vite-env.d.ts` | `/// <reference types="vite/client" />` for ImportMeta.env |
| `frontend/admin/src/index.css` | Tailwind base/components/utilities |
| `frontend/admin/src/main.tsx` | React entry point; StrictMode |
| `frontend/admin/src/App.tsx` | QueryClient, ApiKeyProvider, BrowserRouter, all routes |
| `frontend/admin/src/api/types.ts` | TypeScript interfaces matching backend Pydantic schemas |
| `frontend/admin/src/api/client.ts` | fetch wrapper; reads `X-Api-Key` from localStorage |
| `frontend/admin/src/api/mockData.ts` | Static fixtures matching real backend response shapes |
| `frontend/admin/src/api/queries.ts` | TanStack Query v5 hooks for all pages + mutations |
| `frontend/admin/src/contexts/ApiKeyContext.tsx` | React context for API key state |
| `frontend/admin/src/components/Layout.tsx` | Sidebar (desktop) / top bar (mobile), MockBanner, modal trigger |
| `frontend/admin/src/components/StatusBadge.tsx` | Status badge + `statusValueColor` helper |
| `frontend/admin/src/components/MockBanner.tsx` | Amber banner shown when no API key is set |
| `frontend/admin/src/components/ApiKeyModal.tsx` | Modal for runtime API key entry / clear |
| `frontend/admin/src/pages/QueueOverview.tsx` | `GET /api/v1/metrics/summary` grid of stat cards |
| `frontend/admin/src/pages/JobsList.tsx` | `GET /api/v1/jobs` with status filter |
| `frontend/admin/src/pages/JobDetail.tsx` | `GET /api/v1/jobs/{id}` job fields + payload |
| `frontend/admin/src/pages/WebhookEndpoints.tsx` | `GET /api/v1/webhook-endpoints` list |
| `frontend/admin/src/pages/Deliveries.tsx` | `GET /api/v1/webhook-deliveries` + expandable attempt history |
| `frontend/admin/src/pages/DeadLetter.tsx` | Dead-letter jobs + webhooks with replay buttons |
| `frontend/admin/src/pages/Schedules.tsx` | `GET /api/v1/schedules` list |

### Existing files modified

| File | Change |
|---|---|
| `.gitignore` | Added `frontend/admin/node_modules/`, `dist/`, `.env.local`, `coverage/` |
| `README.md` | Updated Capstone 7 section to reflect Core Build complete (pending verification) |
| `docs/capstone_status.md` | Updated table row 7 and Capstone 7 notes section |

---

## 3. Verification Commands Run

```
npm install
# Result: added 140 packages; 2 moderate dev-dep vulnerabilities (non-blocking)

npm run typecheck
# Result: PASS -- zero TypeScript errors

npm run build
# Result: PASS -- 250 kB JS + 18 kB CSS; no errors or warnings

git diff --check
# Result: PASS -- exit 0; no whitespace errors
```

---

## 4. API Routes Used / Verified

All routes confirmed against actual backend source before implementation:

| Route | Response type |
|---|---|
| `GET /api/v1/metrics/summary` | `dict` with `jobs_by_status`, `webhook_deliveries_by_status`, `schedules_by_status`, `dead_letter_jobs`, `dead_letter_webhooks`, `totals` |
| `GET /api/v1/jobs` | `JobListRead { items: JobRead[], total: int }` |
| `GET /api/v1/jobs/{id}` | `JobRead` |
| `GET /api/v1/webhook-endpoints` | `list[WebhookEndpointRead]` (plain list, not paginated) |
| `GET /api/v1/webhook-deliveries` | `WebhookDeliveryListRead { items: WebhookDeliveryRead[], total: int }` |
| `GET /api/v1/webhook-deliveries/{id}/attempts` | `list[WebhookDeliveryAttemptRead]` |
| `GET /api/v1/dead-letter/jobs` | `JobListRead` |
| `POST /api/v1/dead-letter/jobs/{id}/replay` | `JobRead` |
| `GET /api/v1/dead-letter/webhooks` | `WebhookDeliveryListRead` |
| `POST /api/v1/dead-letter/webhooks/{id}/replay` | `WebhookDeliveryRead` |
| `GET /api/v1/schedules` | `ScheduleListRead { items: ScheduleRead[], total: int }` |

No `GET /api/v1/jobs/{id}/attempts` endpoint exists in the current backend. Job Detail page
displays a note explaining this instead of erroring.

---

## 5. Design Decisions

- **Proxy vs. absolute URL.** The backend has no CORS configuration; the Vite dev proxy forwards
  `/api/*` to `http://localhost:8000` to avoid browser CORS errors. `VITE_API_BASE_URL` in
  `client.ts` defaults to `''` (empty string = relative URL, proxied in dev; same-origin in
  production). If set to an absolute URL (e.g. a remote backend), the client uses it directly.
- **API key security.** Stored in localStorage only. `ApiKeyModal` includes a warning that this
  is a demo-only pattern and should not be used without HTTPS. API key is not in any env file.
- **Mock mode.** When `getApiKey()` returns `null`, all TanStack Query hooks return static mock
  fixtures from `mockData.ts` without making any network requests. MockBanner is shown.
- **Job status enum values.** Confirmed from `app/models/job.py`: `pending`, `running`,
  `succeeded`, `failed`, `dead_letter`, `canceled`. (Not `completed` as the Explore agent
  initially suggested.)
- **Delivery status.** Webhook delivery statuses are plain strings (not an enum in the model):
  `pending`, `sending`, `succeeded`, `failed`, `dead_letter`.
- **Layout.** Left sidebar (gray-900) on desktop; collapsed hamburger top bar on mobile.
  No cards nested inside cards. Operational palette: emerald for active/success, yellow for
  pending, blue for running, red for failed, orange for dead_letter.
- **TypeScript strictness.** `strict: true`, `noUnusedLocals: true`, `noUnusedParameters: true`
  -- all pass without errors.

---

## 6. Successful Checks

| Check | Result |
|---|---|
| `npm install` | PASS -- 140 packages installed |
| `npm run typecheck` | PASS -- 0 TypeScript errors |
| `npm run build` | PASS -- clean Vite production build; 250 kB JS + 18 kB CSS |
| `git diff --check` | PASS -- exit 0 |
| Backend source audit (route paths, response shapes) | PASS -- all routes verified against source |
| Mock data shape audit | PASS -- fixtures match Pydantic response schemas confirmed in source |

---

## 7. Failed Checks

None after three TypeScript fixes applied during implementation:

1. `src/api/client.ts`: Added `src/vite-env.d.ts` (`/// <reference types="vite/client" />`) to
   resolve `ImportMeta.env` error.
2. `vite.config.ts`: Removed `loadEnv` + `process.cwd()` usage (required `@types/node`); proxy
   target is hardcoded to `http://localhost:8000` since that is the invariant local default.
3. `src/pages/Deliveries.tsx`: Replaced complex `ReturnType<...> extends ... infer` type
   extraction with a direct `import type { WebhookDelivery }` -- the inferred conditional type
   was resolving to `never`.

---

## 8. Caveats and Known Risks

- **No Playwright smoke tests yet.** Proof Work will add Playwright with headless Chromium tests
  covering dashboard load, job list render, job detail render, and replay button interaction.
- **No job attempts API endpoint.** `GET /api/v1/jobs/{id}/attempts` is not implemented in the
  backend (Capstone 1-6 scope). The Job Detail page notes this; mock mode shows no mock
  attempts for jobs (only for delivery attempts, which do have a backend endpoint).
- **No backend CORS configuration.** The dashboard depends on the Vite dev proxy for local
  development. A deployed frontend must either be served from the same origin as the backend,
  or CORS headers must be added to the backend.
- **`npm audit` -- 2 moderate severity vulnerabilities** in dev dependencies (not in the app
  bundle). Non-blocking for Core Build; evaluate in Portfolio Work.
- **No frontend CI job yet.** The existing `.github/workflows/ci.yml` has three backend jobs.
  A frontend lint/typecheck/build job is deferred to Portfolio Work.
- **`vite.config.ts` proxy hardcodes `http://localhost:8000`.** Users running the backend on a
  non-standard port in dev must either update the vite.config or set `VITE_API_BASE_URL` to an
  absolute URL.
- Backend Capstone 6 caveats remain in force (mocked tests, no live-DB proof, etc.).

---

## 9. Final Status

**Core Build complete -- pending independent verification; NOT locked.**

All seven pages implement, typecheck passes with zero errors, production build succeeds cleanly.
Mock mode works without a backend. Replay buttons call the correct POST endpoints. No backend
source files were modified.
