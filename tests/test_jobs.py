"""Tests for job create/list/detail routes."""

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
    return SimpleNamespace(
        id=uuid.uuid4(),
        name="Test",
        slug="test",
    )


def _job(
    workspace_id: uuid.UUID,
    job_type: str = "send_email",
    idempotency_key: str | None = None,
) -> SimpleNamespace:
    now = datetime.now(timezone.utc)
    return SimpleNamespace(
        id=uuid.uuid4(),
        workspace_id=workspace_id,
        job_type=job_type,
        status=JobStatus.pending,
        payload={"to": "user@example.com"},
        idempotency_key=idempotency_key,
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


# --- create job ---

async def test_create_job_returns_201(authed_client, ws):
    job = _job(ws.id)

    mock_db = AsyncMock()
    mock_db.add = MagicMock()
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock(side_effect=lambda j: None)

    async def _fake_get_session():
        yield mock_db

    import app.api.routes.jobs as jobs_module
    original_job_cls = jobs_module.Job
    jobs_module.Job = lambda **kwargs: job
    app.dependency_overrides[get_session] = _fake_get_session
    try:
        response = await authed_client.post(
            "/api/v1/jobs",
            json={"job_type": "send_email", "payload": {"to": "user@example.com"}},
        )
    finally:
        jobs_module.Job = original_job_cls
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 201
    data = response.json()
    assert data["job_type"] == "send_email"
    assert data["status"] == "pending"


async def test_create_job_invalid_job_type_returns_422(authed_client):
    response = await authed_client.post(
        "/api/v1/jobs",
        json={"job_type": "bad type with spaces", "payload": {"x": 1}},
    )
    assert response.status_code == 422


async def test_create_job_empty_job_type_returns_422(authed_client):
    response = await authed_client.post(
        "/api/v1/jobs",
        json={"job_type": "", "payload": {"x": 1}},
    )
    assert response.status_code == 422


async def test_create_job_missing_job_type_returns_422(authed_client):
    response = await authed_client.post("/api/v1/jobs", json={"payload": {"x": 1}})
    assert response.status_code == 422


async def test_create_job_empty_payload_returns_422(authed_client):
    response = await authed_client.post(
        "/api/v1/jobs",
        json={"job_type": "send_email", "payload": {}},
    )
    assert response.status_code == 422


async def test_create_job_missing_payload_returns_422(authed_client):
    response = await authed_client.post(
        "/api/v1/jobs",
        json={"job_type": "send_email"},
    )
    assert response.status_code == 422


# --- list jobs ---

async def test_list_jobs_empty(authed_client, ws):
    mock_count = MagicMock()
    mock_count.scalar_one.return_value = 0

    mock_list = MagicMock()
    mock_list.scalars.return_value.all.return_value = []

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(side_effect=[mock_count, mock_list])

    async def _fake_get_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_get_session
    try:
        response = await authed_client.get("/api/v1/jobs")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 0
    assert data["items"] == []


async def test_list_jobs_returns_items(authed_client, ws):
    job = _job(ws.id)

    mock_count = MagicMock()
    mock_count.scalar_one.return_value = 1

    mock_list = MagicMock()
    mock_list.scalars.return_value.all.return_value = [job]

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(side_effect=[mock_count, mock_list])

    async def _fake_get_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_get_session
    try:
        response = await authed_client.get("/api/v1/jobs")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert len(data["items"]) == 1
    assert data["items"][0]["job_type"] == "send_email"


async def test_list_jobs_status_filter(authed_client, ws):
    job = _job(ws.id)

    mock_count = MagicMock()
    mock_count.scalar_one.return_value = 1

    mock_list = MagicMock()
    mock_list.scalars.return_value.all.return_value = [job]

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(side_effect=[mock_count, mock_list])

    async def _fake_get_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_get_session
    try:
        response = await authed_client.get("/api/v1/jobs?status=pending")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["status"] == "pending"


async def test_list_jobs_invalid_status_returns_422(authed_client):
    response = await authed_client.get("/api/v1/jobs?status=not_a_status")
    assert response.status_code == 422


# --- get job detail ---

async def test_get_job_returns_job(authed_client, ws):
    job = _job(ws.id)

    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = job

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    async def _fake_get_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_get_session
    try:
        response = await authed_client.get(f"/api/v1/jobs/{job.id}")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == str(job.id)


async def test_get_job_not_found_returns_404(authed_client, ws):
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    async def _fake_get_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_get_session
    try:
        response = await authed_client.get(f"/api/v1/jobs/{uuid.uuid4()}")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 404


async def test_get_job_invalid_uuid_returns_422(authed_client):
    response = await authed_client.get("/api/v1/jobs/not-a-uuid")
    assert response.status_code == 422


# --- idempotency ---

async def test_create_job_with_idempotency_key_returns_201(authed_client, ws):
    mock_db = AsyncMock()
    mock_db.add = MagicMock()
    mock_db.commit = AsyncMock()

    def _refresh_created_job(job):
        now = datetime.now(timezone.utc)
        job.id = uuid.uuid4()
        job.status = JobStatus.pending
        job.created_at = now
        job.updated_at = now

    mock_db.refresh = AsyncMock(side_effect=_refresh_created_job)

    mock_lookup = MagicMock()
    mock_lookup.scalar_one_or_none.return_value = None
    mock_db.execute = AsyncMock(return_value=mock_lookup)

    async def _fake_get_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_get_session
    try:
        response = await authed_client.post(
            "/api/v1/jobs",
            json={
                "job_type": "send_email",
                "payload": {"to": "u@example.com"},
                "idempotency_key": "key-abc",
            },
        )
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 201
    assert response.json()["idempotency_key"] == "key-abc"

    created_job = mock_db.add.call_args.args[0]
    assert created_job.workspace_id == ws.id
    assert created_job.idempotency_key == "key-abc"


async def test_duplicate_idempotency_key_returns_200_existing(authed_client, ws):
    existing = _job(ws.id, idempotency_key="key-dup")

    mock_lookup = MagicMock()
    mock_lookup.scalar_one_or_none.return_value = existing

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(return_value=mock_lookup)

    async def _fake_get_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_get_session
    try:
        response = await authed_client.post(
            "/api/v1/jobs",
            json={"job_type": "send_email", "payload": {"to": "u@example.com"}, "idempotency_key": "key-dup"},
        )
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 200
    assert response.json()["id"] == str(existing.id)
    assert response.json()["idempotency_key"] == "key-dup"


async def test_idempotency_key_empty_string_returns_422(authed_client):
    response = await authed_client.post(
        "/api/v1/jobs",
        json={"job_type": "send_email", "payload": {"x": 1}, "idempotency_key": ""},
    )
    assert response.status_code == 422


async def test_idempotency_key_too_long_returns_422(authed_client):
    response = await authed_client.post(
        "/api/v1/jobs",
        json={"job_type": "send_email", "payload": {"x": 1}, "idempotency_key": "a" * 256},
    )
    assert response.status_code == 422


async def test_create_job_with_run_after_passes_to_job(authed_client, ws):
    run_after_str = "2099-01-01T00:00:00Z"
    created_jobs: list = []

    import app.api.routes.jobs as jobs_module

    original_job_cls = jobs_module.Job

    def _capture_job(**kwargs):
        j = original_job_cls(**kwargs)
        created_jobs.append(j)
        return j

    def _populate_job(j):
        if not getattr(j, "id", None):
            j.id = uuid.uuid4()
        if not getattr(j, "status", None):
            j.status = "pending"
        now = datetime.now(timezone.utc)
        if not getattr(j, "created_at", None):
            j.created_at = now
        if not getattr(j, "updated_at", None):
            j.updated_at = now

    mock_db = AsyncMock()
    mock_db.add = MagicMock()
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock(side_effect=_populate_job)

    jobs_module.Job = _capture_job

    async def _fake_get_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_get_session
    try:
        response = await authed_client.post(
            "/api/v1/jobs",
            json={"job_type": "send_email", "payload": {"to": "u@example.com"}, "run_after": run_after_str},
        )
    finally:
        jobs_module.Job = original_job_cls
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 201
    assert len(created_jobs) == 1
    assert created_jobs[0].run_after is not None
    assert created_jobs[0].run_after.year == 2099
