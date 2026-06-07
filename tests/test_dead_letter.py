"""Tests for dead-letter list and replay routes."""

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


def _dead_job(workspace_id: uuid.UUID) -> SimpleNamespace:
    now = datetime.now(timezone.utc)
    return SimpleNamespace(
        id=uuid.uuid4(),
        workspace_id=workspace_id,
        job_type="send_email",
        status=JobStatus.dead_letter,
        payload={"to": "u@example.com"},
        idempotency_key=None,
        run_after=now,
        created_at=now,
        updated_at=now,
    )


def _dead_delivery(workspace_id: uuid.UUID) -> SimpleNamespace:
    now = datetime.now(timezone.utc)
    return SimpleNamespace(
        id=uuid.uuid4(),
        workspace_id=workspace_id,
        job_id=uuid.uuid4(),
        endpoint_id=uuid.uuid4(),
        event_type="job.completed",
        status="dead_letter",
        payload_json={"event": "job.completed"},
        next_attempt_at=now,
        attempt_count=5,
        max_attempts=5,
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


# ---------------------------------------------------------------------------
# GET /api/v1/dead-letter/jobs
# ---------------------------------------------------------------------------


async def test_list_dead_letter_jobs_empty(authed_client, ws):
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
        response = await authed_client.get("/api/v1/dead-letter/jobs")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 0
    assert data["items"] == []


async def test_list_dead_letter_jobs_returns_items(authed_client, ws):
    job = _dead_job(ws.id)

    mock_count = MagicMock()
    mock_count.scalar_one.return_value = 1

    mock_list = MagicMock()
    mock_list.scalars.return_value.all.return_value = [job]

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(side_effect=[mock_count, mock_list])

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        response = await authed_client.get("/api/v1/dead-letter/jobs")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["status"] == "dead_letter"


# ---------------------------------------------------------------------------
# POST /api/v1/dead-letter/jobs/{job_id}/replay
# ---------------------------------------------------------------------------


async def test_replay_dead_letter_job_returns_pending(authed_client, ws):
    job = _dead_job(ws.id)

    mock_lookup = MagicMock()
    mock_lookup.scalar_one_or_none.return_value = job

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(return_value=mock_lookup)
    mock_db.add = MagicMock()
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock(side_effect=lambda j: setattr(j, "status", JobStatus.pending))

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        response = await authed_client.post(f"/api/v1/dead-letter/jobs/{job.id}/replay")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 200
    # Status was mutated by apply_transition + refresh side_effect
    assert job.status == JobStatus.pending


async def test_replay_dead_letter_job_writes_audit_event(authed_client, ws):
    from app.models.audit import AuditEvent

    job = _dead_job(ws.id)
    added_objects: list = []

    mock_lookup = MagicMock()
    mock_lookup.scalar_one_or_none.return_value = job

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(return_value=mock_lookup)
    mock_db.add = MagicMock(side_effect=added_objects.append)
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock(side_effect=lambda j: None)

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        await authed_client.post(f"/api/v1/dead-letter/jobs/{job.id}/replay")
    finally:
        app.dependency_overrides.pop(get_session, None)

    audit = next((o for o in added_objects if isinstance(o, AuditEvent)), None)
    assert audit is not None
    assert audit.event_type == "dead_letter_job_replayed"
    assert audit.actor_type == "api_key"
    assert audit.entity_type == "job"
    assert audit.entity_id == job.id


async def test_replay_dead_letter_job_not_found_returns_404(authed_client, ws):
    mock_lookup = MagicMock()
    mock_lookup.scalar_one_or_none.return_value = None

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(return_value=mock_lookup)

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        response = await authed_client.post(f"/api/v1/dead-letter/jobs/{uuid.uuid4()}/replay")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 404


async def test_replay_dead_letter_job_cross_tenant_returns_404(ws):
    other_ws = _workspace()
    job = _dead_job(other_ws.id)

    # Cross-tenant query returns None (workspace_id filter)
    mock_lookup = MagicMock()
    mock_lookup.scalar_one_or_none.return_value = None

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(return_value=mock_lookup)

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[require_workspace] = lambda: ws
    app.dependency_overrides[get_session] = _fake_session
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            response = await c.post(f"/api/v1/dead-letter/jobs/{job.id}/replay")
    finally:
        app.dependency_overrides.pop(require_workspace, None)
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 404


async def test_replay_non_dead_letter_job_returns_409(authed_client, ws):
    job = _dead_job(ws.id)
    job.status = JobStatus.succeeded  # succeeded has no valid transitions

    mock_lookup = MagicMock()
    mock_lookup.scalar_one_or_none.return_value = job

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(return_value=mock_lookup)

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        response = await authed_client.post(f"/api/v1/dead-letter/jobs/{job.id}/replay")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 409


# ---------------------------------------------------------------------------
# GET /api/v1/dead-letter/webhooks
# ---------------------------------------------------------------------------


async def test_list_dead_letter_webhooks_empty(authed_client, ws):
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
        response = await authed_client.get("/api/v1/dead-letter/webhooks")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 200
    assert response.json()["total"] == 0


async def test_list_dead_letter_webhooks_returns_items(authed_client, ws):
    delivery = _dead_delivery(ws.id)

    mock_count = MagicMock()
    mock_count.scalar_one.return_value = 1

    mock_list = MagicMock()
    mock_list.scalars.return_value.all.return_value = [delivery]

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(side_effect=[mock_count, mock_list])

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        response = await authed_client.get("/api/v1/dead-letter/webhooks")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["status"] == "dead_letter"


# ---------------------------------------------------------------------------
# POST /api/v1/dead-letter/webhooks/{delivery_id}/replay
# ---------------------------------------------------------------------------


async def test_replay_dead_letter_webhook_resets_to_pending(authed_client, ws):
    delivery = _dead_delivery(ws.id)

    mock_lookup = MagicMock()
    mock_lookup.scalar_one_or_none.return_value = delivery

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(return_value=mock_lookup)
    mock_db.add = MagicMock()
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock(side_effect=lambda d: None)

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        response = await authed_client.post(
            f"/api/v1/dead-letter/webhooks/{delivery.id}/replay"
        )
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 200
    # Replay resets status and attempt_count (full retry budget)
    assert delivery.status == "pending"
    assert delivery.attempt_count == 0


async def test_replay_dead_letter_webhook_writes_audit_event(authed_client, ws):
    from app.models.audit import AuditEvent

    delivery = _dead_delivery(ws.id)
    added_objects: list = []

    mock_lookup = MagicMock()
    mock_lookup.scalar_one_or_none.return_value = delivery

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(return_value=mock_lookup)
    mock_db.add = MagicMock(side_effect=added_objects.append)
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock(side_effect=lambda d: None)

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        await authed_client.post(f"/api/v1/dead-letter/webhooks/{delivery.id}/replay")
    finally:
        app.dependency_overrides.pop(get_session, None)

    audit = next((o for o in added_objects if isinstance(o, AuditEvent)), None)
    assert audit is not None
    assert audit.event_type == "dead_letter_webhook_replayed"
    assert audit.actor_type == "api_key"
    assert audit.entity_type == "webhook_delivery"
    assert audit.entity_id == delivery.id


async def test_replay_dead_letter_webhook_not_found_returns_404(authed_client, ws):
    mock_lookup = MagicMock()
    mock_lookup.scalar_one_or_none.return_value = None

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(return_value=mock_lookup)

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        response = await authed_client.post(
            f"/api/v1/dead-letter/webhooks/{uuid.uuid4()}/replay"
        )
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 404


async def test_replay_dead_letter_webhook_cross_tenant_returns_404(ws):
    other_ws = _workspace()
    delivery = _dead_delivery(other_ws.id)

    mock_lookup = MagicMock()
    mock_lookup.scalar_one_or_none.return_value = None

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(return_value=mock_lookup)

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[require_workspace] = lambda: ws
    app.dependency_overrides[get_session] = _fake_session
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            response = await c.post(f"/api/v1/dead-letter/webhooks/{delivery.id}/replay")
    finally:
        app.dependency_overrides.pop(require_workspace, None)
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 404


async def test_replay_non_dead_letter_webhook_returns_409(authed_client, ws):
    delivery = _dead_delivery(ws.id)
    delivery.status = "pending"  # not dead_letter

    mock_lookup = MagicMock()
    mock_lookup.scalar_one_or_none.return_value = delivery

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(return_value=mock_lookup)

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        response = await authed_client.post(
            f"/api/v1/dead-letter/webhooks/{delivery.id}/replay"
        )
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 409
