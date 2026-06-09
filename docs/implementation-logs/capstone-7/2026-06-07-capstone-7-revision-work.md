# Capstone 7 Revision Work

- Date: 2026-06-07
- Role: Claude Code (Revision Work)
- Backend changes: **NONE**
- Previous stage summary: `Proof Work complete (2026-06-07)`, `Pre-Revision Summary complete`, Revision Work pending.

## Scope and outcomes

- Frontend/dashboard polish focused on clarity and stability of error and layout behavior for
  deployment in local and mock-only runs.
- Kept all changes in `frontend/admin` and docs; no backend or CI workflow changes.

## Changes made

1. Improved API error handling clarity in frontend pages
   - Added `ApiError` shape in `frontend/admin/src/api/client.ts` for typed handling of status/message details.
   - Added explicit `401`/`404` messaging for:
     - `frontend/admin/src/pages/JobDetail.tsx`
     - `frontend/admin/src/pages/DeadLetter.tsx` (list fetch + replay paths)
   - Kept non-`401`/`404` behavior aligned with existing `error.message`.

2. NARROW viewport overflow control (`<= 768px`)
   - Added responsive width constraints (`w-full`, `min-w-0`, `overflow-x-hidden`) on dashboard page
     wrappers:
     `QueueOverview`, `JobsList`, `Deliveries`, `WebhookEndpoints`, `Schedules`, `DeadLetter`.
   - Added global content panel guard in `frontend/admin/src/components/Layout.tsx` (`overflow-x-hidden` on `<main>`).

3. Removed visible placeholder-like text / clarified mock-vs-live mode
   - Reworded mock-mode banner and added explicit `mock data` / `live data` chips in sidebar header and
     mobile top bar (`frontend/admin/src/components/MockBanner.tsx`, `frontend/admin/src/components/Layout.tsx`).

4. Confirmed frontend API paths match backend routes used by Capstone 6
   - Introduced `frontend/admin/src/api/endpoints.ts` as a central route map.
   - Rewired data fetch hooks in `frontend/admin/src/api/queries.ts` to use shared route constants.
   - Verified no stale or Capstone-6-missing endpoint remained in page/query usage.

5. Documentation and revision logging
   - Updated `README.md` and `docs/capstone_status.md` to mark Revision Work complete, pending independent
     verification; NOT locked.
   - Added this revision log.

## Validation run

- `cd frontend/admin && npm run typecheck` — PASS
- `cd frontend/admin && npm run build` — PASS
- `cd frontend/admin && npm run test` — FAIL in this sandbox (`EPERM` binding `127.0.0.1:4173` for Playwright web-server)
- `git diff --check` — PASS
- Frontend Playwright tests covering the revision items were added/updated in
  `frontend/admin/tests/capstone7-proof-work.spec.ts`.

Final status: Revision Work complete (pending independent verification), NOT locked.
