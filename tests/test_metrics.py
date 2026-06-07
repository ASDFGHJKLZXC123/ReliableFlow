"""Tests for GET /api/v1/metrics/summary."""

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


def _make_execute_side_effects(
    job_rows=(),
    wh_rows=(),
    sched_rows=(),
):
    """Return three AsyncMock execute results in query order."""

    def _result(rows):
        m = MagicMock()
        m.__iter__ = MagicMock(return_value=iter(rows))
        return m

    async def _execute(stmt):
        calls = _execute._calls
        _execute._calls += 1
        if calls == 0:
            return _result(job_rows)
        if calls == 1:
            return _result(wh_rows)
        return _result(sched_rows)

    _execute._calls = 0
    return _execute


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


# --- happy path ---


async def test_summary_200_shape(authed_client, ws):
    mock_db = AsyncMock()
    mock_db.execute = _make_execute_side_effects(
        job_rows=[("pending", 3), ("running", 1), ("dead_letter", 2)],
        wh_rows=[("pending", 5), ("succeeded", 4), ("dead_letter", 1)],
        sched_rows=[(True, 6), (False, 2)],
    )

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        resp = await authed_client.get("/api/v1/metrics/summary")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert resp.status_code == 200
    data = resp.json()

    assert data["workspace_id"] == str(ws.id)
    assert data["jobs_by_status"]["pending"] == 3
    assert data["jobs_by_status"]["running"] == 1
    assert data["dead_letter_jobs"] == 2
    assert data["webhook_deliveries_by_status"]["pending"] == 5
    assert data["webhook_deliveries_by_status"]["succeeded"] == 4
    assert data["dead_letter_webhooks"] == 1
    assert data["schedules_by_status"]["active"] == 6
    assert data["schedules_by_status"]["inactive"] == 2
    assert data["totals"]["jobs"] == 6
    assert data["totals"]["webhook_deliveries"] == 10
    assert data["totals"]["schedules"] == 8


async def test_summary_empty_workspace(authed_client, ws):
    mock_db = AsyncMock()
    mock_db.execute = _make_execute_side_effects()

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        resp = await authed_client.get("/api/v1/metrics/summary")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert resp.status_code == 200
    data = resp.json()
    assert data["totals"]["jobs"] == 0
    assert data["dead_letter_jobs"] == 0
    assert data["dead_letter_webhooks"] == 0
    assert data["schedules_by_status"] == {"active": 0, "inactive": 0}


async def test_summary_workspace_id_in_response(authed_client, ws):
    """workspace_id in response must match authenticated workspace, not a global value."""
    mock_db = AsyncMock()
    mock_db.execute = _make_execute_side_effects()

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        resp = await authed_client.get("/api/v1/metrics/summary")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert resp.json()["workspace_id"] == str(ws.id)


async def test_summary_execute_called_with_workspace_filter(ws):
    """Verify each execute call receives a statement that has been filtered by ws.id."""
    captured = []

    mock_db = AsyncMock()

    async def _capturing_execute(stmt):
        captured.append(stmt)
        m = MagicMock()
        m.__iter__ = MagicMock(return_value=iter([]))
        return m

    mock_db.execute = _capturing_execute

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[require_workspace] = lambda: ws
    app.dependency_overrides[get_session] = _fake_session
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            resp = await c.get("/api/v1/metrics/summary")
    finally:
        app.dependency_overrides.pop(require_workspace, None)
        app.dependency_overrides.pop(get_session, None)

    assert resp.status_code == 200
    # Three queries: jobs, webhook_deliveries, schedules
    assert len(captured) == 3
    # Each statement's where clause must reference workspace_id
    for stmt in captured:
        where_str = str(stmt.whereclause)
        assert "workspace_id" in where_str, f"workspace_id filter missing: {where_str}"


# --- auth guard ---


async def test_summary_no_auth_returns_401():
    # No dependency override; require_workspace will reject missing header
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        resp = await c.get("/api/v1/metrics/summary")
    assert resp.status_code == 401
