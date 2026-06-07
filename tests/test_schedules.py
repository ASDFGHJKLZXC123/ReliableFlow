"""Tests for schedule CRUD routes."""

import uuid
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import ASGITransport, AsyncClient

from app.api.deps import require_workspace
from app.db.session import get_session
from app.main import app


def _workspace() -> SimpleNamespace:
    now = datetime.now(timezone.utc)
    return SimpleNamespace(id=uuid.uuid4(), name="WS", slug="ws", created_at=now)


def _schedule(workspace_id: uuid.UUID, *, is_active: bool = True) -> SimpleNamespace:
    now = datetime.now(timezone.utc)
    return SimpleNamespace(
        id=uuid.uuid4(),
        workspace_id=workspace_id,
        name="Nightly Report",
        job_type="report.generate",
        cron_expression="0 2 * * *",
        payload_template_json={"report": "daily"},
        is_active=is_active,
        last_run_at=None,
        next_run_at=now,
        created_at=now,
        updated_at=now,
    )


@pytest.fixture
def ws():
    return _workspace()


@pytest.fixture
async def authed_client(ws):
    app.dependency_overrides[require_workspace] = lambda: ws
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            yield c
    finally:
        app.dependency_overrides.pop(require_workspace, None)
        app.dependency_overrides.pop(get_session, None)


# --- POST /api/v1/schedules ---


async def test_create_schedule_returns_201(authed_client, ws):
    sched = _schedule(ws.id)

    mock_db = AsyncMock()
    mock_db.add = MagicMock()
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock(side_effect=lambda s: None)

    import app.api.routes.schedules as sched_module

    orig_cls = sched_module.ScheduledJob
    sched_module.ScheduledJob = lambda **kwargs: sched

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        response = await authed_client.post(
            "/api/v1/schedules",
            json={
                "name": "Nightly Report",
                "job_type": "report.generate",
                "cron_expression": "0 2 * * *",
                "payload_template_json": {"report": "daily"},
            },
        )
    finally:
        sched_module.ScheduledJob = orig_cls
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Nightly Report"
    assert data["cron_expression"] == "0 2 * * *"


async def test_create_schedule_invalid_cron_returns_422(authed_client):
    response = await authed_client.post(
        "/api/v1/schedules",
        json={
            "name": "Bad Cron",
            "job_type": "report.generate",
            "cron_expression": "not a cron",
            "payload_template_json": {"x": 1},
        },
    )
    assert response.status_code == 422


async def test_create_schedule_missing_cron_returns_422(authed_client):
    response = await authed_client.post(
        "/api/v1/schedules",
        json={
            "name": "No Cron",
            "job_type": "report.generate",
            "payload_template_json": {"x": 1},
        },
    )
    assert response.status_code == 422


# --- GET /api/v1/schedules ---


async def test_list_schedules_empty(authed_client, ws):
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
        response = await authed_client.get("/api/v1/schedules")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 200
    assert response.json()["total"] == 0
    assert response.json()["items"] == []


async def test_list_schedules_returns_items(authed_client, ws):
    sched = _schedule(ws.id)

    mock_count = MagicMock()
    mock_count.scalar_one.return_value = 1

    mock_list = MagicMock()
    mock_list.scalars.return_value.all.return_value = [sched]

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(side_effect=[mock_count, mock_list])

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        response = await authed_client.get("/api/v1/schedules")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["name"] == "Nightly Report"


# --- GET /api/v1/schedules/{schedule_id} ---


async def test_get_schedule_returns_detail(authed_client, ws):
    sched = _schedule(ws.id)

    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = sched

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        response = await authed_client.get(f"/api/v1/schedules/{sched.id}")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 200
    assert response.json()["id"] == str(sched.id)


async def test_get_schedule_not_found_returns_404(authed_client, ws):
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        response = await authed_client.get(f"/api/v1/schedules/{uuid.uuid4()}")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 404


async def test_get_schedule_cross_tenant_returns_404(ws):
    other_ws = _workspace()
    sched = _schedule(other_ws.id)

    mock_result = MagicMock()
    # Route filters by workspace_id; cross-tenant query returns None
    mock_result.scalar_one_or_none.return_value = None

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[require_workspace] = lambda: ws
    app.dependency_overrides[get_session] = _fake_session
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            response = await c.get(f"/api/v1/schedules/{sched.id}")
    finally:
        app.dependency_overrides.pop(require_workspace, None)
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 404


# --- PATCH /api/v1/schedules/{schedule_id} ---


async def test_patch_schedule_updates_name(authed_client, ws):
    sched = _schedule(ws.id)

    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = sched

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock(side_effect=lambda s: None)

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        response = await authed_client.patch(
            f"/api/v1/schedules/{sched.id}",
            json={"name": "Updated Name"},
        )
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 200
    assert sched.name == "Updated Name"


async def test_patch_schedule_invalid_cron_returns_422(authed_client, ws):
    response = await authed_client.patch(
        f"/api/v1/schedules/{uuid.uuid4()}",
        json={"cron_expression": "bad cron"},
    )
    assert response.status_code == 422


async def test_patch_schedule_not_found_returns_404(authed_client, ws):
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        response = await authed_client.patch(
            f"/api/v1/schedules/{uuid.uuid4()}",
            json={"name": "New"},
        )
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 404


# --- DELETE /api/v1/schedules/{schedule_id} ---


async def test_delete_schedule_returns_204(authed_client, ws):
    sched = _schedule(ws.id)

    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = sched

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.delete = AsyncMock()
    mock_db.commit = AsyncMock()

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        response = await authed_client.delete(f"/api/v1/schedules/{sched.id}")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 204
    mock_db.delete.assert_called_once_with(sched)


async def test_delete_schedule_not_found_returns_404(authed_client, ws):
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        response = await authed_client.delete(f"/api/v1/schedules/{uuid.uuid4()}")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 404
