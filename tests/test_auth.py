"""Tests for API key authentication dependency."""

import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.security import generate_api_key, hash_api_key, verify_api_key
from app.db.session import get_session
from app.main import app


# --- unit tests for security helpers ---


def test_generate_api_key_has_prefix():
    raw_key, key_hash = generate_api_key()
    assert raw_key.startswith("rfk_")
    assert len(raw_key) == 68  # "rfk_" + 64 hex chars


def test_hash_api_key_is_deterministic():
    raw_key, _ = generate_api_key()
    assert hash_api_key(raw_key) == hash_api_key(raw_key)


def test_verify_api_key_valid():
    raw_key, key_hash = generate_api_key()
    assert verify_api_key(raw_key, key_hash) is True


def test_verify_api_key_invalid():
    _, key_hash = generate_api_key()
    assert verify_api_key("rfk_nottheright", key_hash) is False


# --- integration-style auth tests against the FastAPI app ---


def _make_mock_api_key(raw_key: str, is_revoked: bool = False) -> MagicMock:
    ws = MagicMock()
    ws.id = uuid.uuid4()
    ws.name = "Test WS"
    ws.slug = "test-ws"

    ak = MagicMock()
    ak.id = uuid.uuid4()
    ak.workspace_id = ws.id
    ak.name = "test key"
    ak.key_hash = hash_api_key(raw_key)
    ak.key_prefix = raw_key[:12]
    ak.is_revoked = is_revoked
    ak.workspace = ws
    return ak


@pytest.fixture
def raw_key_and_api_key():
    raw_key, _ = generate_api_key()
    ak = _make_mock_api_key(raw_key)
    return raw_key, ak


@pytest.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


async def test_missing_auth_header_returns_401(client):
    response = await client.get("/api/v1/jobs")
    assert response.status_code == 401


async def test_invalid_api_key_returns_401(client):
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    async def _fake_get_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_get_session
    try:
        response = await client.get(
            "/api/v1/jobs",
            headers={
                "X-Api-Key": "rfk_notarealkey12345678901234567890123456789012345678901234567890"
            },
        )
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 401
    assert "Invalid" in response.json()["detail"]


async def test_revoked_api_key_returns_401(client, raw_key_and_api_key):
    raw_key, ak = raw_key_and_api_key
    ak.is_revoked = True

    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = ak
    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(return_value=mock_result)

    async def _fake_get_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_get_session
    try:
        response = await client.get(
            "/api/v1/jobs",
            headers={"X-Api-Key": raw_key},
        )
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 401
    assert "revoked" in response.json()["detail"].lower()


async def test_valid_api_key_passes_auth(client, raw_key_and_api_key):
    raw_key, ak = raw_key_and_api_key

    mock_auth_result = MagicMock()
    mock_auth_result.scalar_one_or_none.return_value = ak

    mock_jobs_count = MagicMock()
    mock_jobs_count.scalar_one.return_value = 0

    mock_jobs_list = MagicMock()
    mock_jobs_list.scalars.return_value.all.return_value = []

    mock_db = AsyncMock()
    mock_db.execute = AsyncMock(side_effect=[mock_auth_result, mock_jobs_count, mock_jobs_list])

    async def _fake_get_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_get_session
    try:
        response = await client.get(
            "/api/v1/jobs",
            headers={"X-Api-Key": raw_key},
        )
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 200
