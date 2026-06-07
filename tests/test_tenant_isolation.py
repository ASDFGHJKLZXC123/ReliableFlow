"""Mocked query-shape and route-behavior tenant isolation tests.

Tests use mocked DB sessions to verify that routes include workspace_id in
query WHERE clauses and return 404/empty results for cross-workspace access.
These tests do not prove live DB data isolation; no live-DB verification is
performed (deferred to Capstone 6).
"""

import uuid
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import ASGITransport, AsyncClient

from app.api.deps import require_workspace
from app.db.session import get_session
from app.main import app
from app.models.job import JobStatus


def _workspace() -> SimpleNamespace:
    now = datetime.now(timezone.utc)
    return SimpleNamespace(id=uuid.uuid4(), name="WS", slug="ws", created_at=now)


def _job(workspace_id: uuid.UUID) -> SimpleNamespace:
    now = datetime.now(timezone.utc)
    return SimpleNamespace(
        id=uuid.uuid4(),
        workspace_id=workspace_id,
        job_type="send_email",
        status=JobStatus.pending,
        payload={"to": "u@example.com"},
        idempotency_key=None,
        created_at=now,
        updated_at=now,
    )


@pytest.fixture
def ws_a():
    return _workspace()


@pytest.fixture
def ws_b():
    return _workspace()


@pytest.fixture
async def client_a(ws_a):
    app.dependency_overrides[require_workspace] = lambda: ws_a
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            yield c
    finally:
        app.dependency_overrides.pop(require_workspace, None)
        app.dependency_overrides.pop(get_session, None)


# ---------------------------------------------------------------------------
# Job route isolation
# ---------------------------------------------------------------------------


async def test_list_jobs_query_filters_by_workspace_id(client_a):
    """GET /jobs queries must include workspace_id in WHERE clause."""
    mock_count = MagicMock()
    mock_count.scalar_one.return_value = 0
    mock_list = MagicMock()
    mock_list.scalars.return_value.all.return_value = []

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(side_effect=[mock_count, mock_list])

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        resp = await client_a.get("/api/v1/jobs")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert resp.status_code == 200
    for call in mock_db.execute.call_args_list:
        assert "workspace_id" in str(call.args[0]).lower()


async def test_list_jobs_does_not_return_other_workspace_jobs(client_a, ws_b):
    """GET /jobs for ws_a must not return jobs belonging to ws_b."""
    mock_count = MagicMock()
    mock_count.scalar_one.return_value = 0
    mock_list = MagicMock()
    mock_list.scalars.return_value.all.return_value = []

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(side_effect=[mock_count, mock_list])

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        resp = await client_a.get("/api/v1/jobs")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 0
    assert data["items"] == []


async def test_get_job_wrong_workspace_returns_404(client_a, ws_b):
    """GET /jobs/{id} for a job owned by ws_b returns 404 when authed as ws_a."""
    job_b = _job(ws_b.id)

    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        resp = await client_a.get(f"/api/v1/jobs/{job_b.id}")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert resp.status_code == 404
    assert "workspace_id" in str(mock_db.execute.call_args.args[0]).lower()


async def test_get_job_query_filters_by_workspace_id(client_a):
    """GET /jobs/{id} query must include workspace_id filter."""
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        await client_a.get(f"/api/v1/jobs/{uuid.uuid4()}")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert "workspace_id" in str(mock_db.execute.call_args.args[0]).lower()


async def test_create_job_uses_authenticated_workspace_id(client_a, ws_a):
    """POST /jobs must assign the authenticated workspace's id, not any caller-supplied value."""
    created_jobs: list = []

    import app.api.routes.jobs as jobs_module

    original_cls = jobs_module.Job

    def _capture(**kwargs):
        j = original_cls(**kwargs)
        created_jobs.append(j)
        return j

    mock_db = AsyncMock()
    mock_db.add = MagicMock()
    mock_db.commit = AsyncMock()

    def _populate(j):
        now = datetime.now(timezone.utc)
        if not getattr(j, "id", None):
            j.id = uuid.uuid4()
        if not getattr(j, "status", None):
            j.status = "pending"
        if not getattr(j, "created_at", None):
            j.created_at = now
        if not getattr(j, "updated_at", None):
            j.updated_at = now

    mock_db.refresh = AsyncMock(side_effect=_populate)
    jobs_module.Job = _capture

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        resp = await client_a.post(
            "/api/v1/jobs",
            json={"job_type": "send_email", "payload": {"to": "u@example.com"}},
        )
    finally:
        jobs_module.Job = original_cls
        app.dependency_overrides.pop(get_session, None)

    assert resp.status_code == 201
    assert len(created_jobs) == 1
    assert created_jobs[0].workspace_id == ws_a.id


# ---------------------------------------------------------------------------
# Webhook endpoint route isolation
# ---------------------------------------------------------------------------


async def test_list_endpoints_query_filters_by_workspace_id(client_a):
    """GET /webhook-endpoints query must include workspace_id filter."""
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = []

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        resp = await client_a.get("/api/v1/webhook-endpoints")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert resp.status_code == 200
    assert "workspace_id" in str(mock_db.execute.call_args.args[0]).lower()


async def test_get_endpoint_wrong_workspace_returns_404(client_a):
    """GET /webhook-endpoints/{id} for another workspace's endpoint returns 404."""
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        resp = await client_a.get(f"/api/v1/webhook-endpoints/{uuid.uuid4()}")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert resp.status_code == 404
    assert "workspace_id" in str(mock_db.execute.call_args.args[0]).lower()


async def test_patch_endpoint_wrong_workspace_returns_404(client_a):
    """PATCH /webhook-endpoints/{id} for another workspace's endpoint returns 404."""
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        resp = await client_a.patch(
            f"/api/v1/webhook-endpoints/{uuid.uuid4()}",
            json={"is_active": False},
        )
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert resp.status_code == 404
    assert "workspace_id" in str(mock_db.execute.call_args.args[0]).lower()


async def test_delete_endpoint_wrong_workspace_returns_404(client_a):
    """DELETE /webhook-endpoints/{id} for another workspace's endpoint returns 404."""
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        resp = await client_a.delete(f"/api/v1/webhook-endpoints/{uuid.uuid4()}")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert resp.status_code == 404
    assert "workspace_id" in str(mock_db.execute.call_args.args[0]).lower()


# ---------------------------------------------------------------------------
# Webhook delivery route isolation
# ---------------------------------------------------------------------------


async def test_list_deliveries_query_filters_by_workspace_id(client_a):
    """GET /webhook-deliveries queries must include workspace_id filter."""
    count_result = MagicMock()
    count_result.scalar_one.return_value = 0
    items_result = MagicMock()
    items_result.scalars.return_value.all.return_value = []

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(side_effect=[count_result, items_result])

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        resp = await client_a.get("/api/v1/webhook-deliveries")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert resp.status_code == 200
    for call in mock_db.execute.call_args_list:
        assert "workspace_id" in str(call.args[0]).lower()


async def test_get_delivery_wrong_workspace_returns_404(client_a):
    """GET /webhook-deliveries/{id} for another workspace's delivery returns 404."""
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        resp = await client_a.get(f"/api/v1/webhook-deliveries/{uuid.uuid4()}")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert resp.status_code == 404
    assert "workspace_id" in str(mock_db.execute.call_args.args[0]).lower()


# ---------------------------------------------------------------------------
# Schedule route isolation
# ---------------------------------------------------------------------------


async def test_list_schedules_query_filters_by_workspace_id(client_a):
    """GET /schedules queries must include workspace_id in WHERE clause."""
    count_result = MagicMock()
    count_result.scalar_one.return_value = 0
    items_result = MagicMock()
    items_result.scalars.return_value.all.return_value = []

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(side_effect=[count_result, items_result])

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        resp = await client_a.get("/api/v1/schedules")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert resp.status_code == 200
    for call in mock_db.execute.call_args_list:
        assert "workspace_id" in str(call.args[0]).lower()


async def test_get_schedule_wrong_workspace_returns_404(client_a):
    """GET /schedules/{id} for another workspace's schedule returns 404."""
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        resp = await client_a.get(f"/api/v1/schedules/{uuid.uuid4()}")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert resp.status_code == 404
    assert "workspace_id" in str(mock_db.execute.call_args.args[0]).lower()


async def test_delete_schedule_wrong_workspace_returns_404(client_a):
    """DELETE /schedules/{id} for another workspace's schedule returns 404."""
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        resp = await client_a.delete(f"/api/v1/schedules/{uuid.uuid4()}")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert resp.status_code == 404
    assert "workspace_id" in str(mock_db.execute.call_args.args[0]).lower()


# ---------------------------------------------------------------------------
# Dead-letter route isolation
# ---------------------------------------------------------------------------


async def test_list_dead_letter_jobs_query_filters_by_workspace_id(client_a):
    """GET /dead-letter/jobs queries must include workspace_id filter."""
    count_result = MagicMock()
    count_result.scalar_one.return_value = 0
    items_result = MagicMock()
    items_result.scalars.return_value.all.return_value = []

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(side_effect=[count_result, items_result])

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        resp = await client_a.get("/api/v1/dead-letter/jobs")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert resp.status_code == 200
    for call in mock_db.execute.call_args_list:
        assert "workspace_id" in str(call.args[0]).lower()


async def test_replay_dead_letter_job_wrong_workspace_returns_404(client_a):
    """POST /dead-letter/jobs/{id}/replay for another workspace's job returns 404."""
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        resp = await client_a.post(f"/api/v1/dead-letter/jobs/{uuid.uuid4()}/replay")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert resp.status_code == 404
    assert "workspace_id" in str(mock_db.execute.call_args.args[0]).lower()
