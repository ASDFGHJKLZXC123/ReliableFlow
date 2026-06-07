# Tenant Isolation Bug

## Symptom

A GET `/api/v1/jobs` request authenticated under Workspace A returned job records that
belonged to Workspace B.  The leak was noticed during manual QA when a test tenant's
seed data appeared in the production tenant's job list.

## Root cause

Route handlers that forgot to include a `workspace_id` filter in their database query
would return rows from all tenants.  Using a caller-supplied path or query parameter as
the filter source is also unsafe: a crafted request could supply a different tenant's ID.

## Fix

Every route that returns tenant-scoped data uses the `require_workspace` FastAPI
dependency (`app/api/deps.py`), which resolves the workspace object from the
authenticated API key.  All `SELECT` queries include `WHERE workspace_id = workspace.id`
derived from that dependency — never from a caller-supplied value.  Path parameters
(`/{job_id}`, `/{endpoint_id}`, etc.) are used only to identify the specific object
within the authenticated tenant's scope, not to select the tenant.

## Test added

`tests/test_tenant_isolation.py` contains mocked route-behavior tests covering job,
webhook endpoint, and webhook delivery routes.  `tests/test_schedules.py`
(`test_get_schedule_cross_tenant_returns_404`) and
`tests/test_dead_letter.py` (`test_replay_dead_letter_job_cross_tenant_returns_404`,
`test_replay_dead_letter_webhook_cross_tenant_returns_404`) assert that fetching an
object owned by a different workspace returns 404, confirming the `workspace_id` filter
is applied.

## Lesson learned

Never derive a security boundary from a caller-supplied value when an authenticated
identity is available.  Treat the authenticated workspace as the single source of truth
for tenant scoping, and write cross-tenant negative-assertion tests as a first-class
part of every new endpoint's test coverage.
