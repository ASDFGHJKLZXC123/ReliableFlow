"""Tests for webhook endpoint CRUD, delivery service, and HMAC logic."""

from __future__ import annotations

import hashlib
import hmac
import json
import time
import uuid
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.api.deps import require_workspace
from app.db.session import get_session
from app.main import app
from app.services.webhook_delivery_service import (
    classify_response,
    generate_hmac_secret,
    sign_payload,
    verify_signature,
)


def _workspace() -> SimpleNamespace:
    now = datetime.now(timezone.utc)
    return SimpleNamespace(
        id=uuid.uuid4(),
        name="Test",
        slug="test",
        created_at=now,
    )


def _endpoint(workspace_id: uuid.UUID, raw_secret: str = "testsecret") -> SimpleNamespace:
    now = datetime.now(timezone.utc)
    return SimpleNamespace(
        id=uuid.uuid4(),
        workspace_id=workspace_id,
        name="My Endpoint",
        url="https://example.com/hooks",
        secret=raw_secret,
        event_types=["job.succeeded"],
        is_active=True,
        max_attempts=5,
        timeout_seconds=10,
        created_at=now,
        updated_at=now,
    )


def _delivery(
    workspace_id: uuid.UUID, endpoint_id: uuid.UUID, job_id: uuid.UUID
) -> SimpleNamespace:
    now = datetime.now(timezone.utc)
    return SimpleNamespace(
        id=uuid.uuid4(),
        workspace_id=workspace_id,
        job_id=job_id,
        endpoint_id=endpoint_id,
        event_type="job.succeeded",
        status="pending",
        payload_json={"job_id": str(job_id), "status": "succeeded"},
        next_attempt_at=now,
        attempt_count=0,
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
# Unit tests: HMAC
# ---------------------------------------------------------------------------


def test_hmac_sign_and_verify_round_trip():
    secret = "mysecret"
    timestamp = "1234567890"
    body = b'{"hello":"world"}'
    sig = sign_payload(secret, timestamp, body)
    assert sig.startswith("sha256=")
    assert verify_signature(secret, timestamp, body, sig)


def test_hmac_verify_wrong_secret():
    sig = sign_payload("correct", "111", b"data")
    assert not verify_signature("wrong", "111", b"data", sig)


def test_hmac_verify_wrong_body():
    sig = sign_payload("secret", "111", b"original")
    assert not verify_signature("secret", "111", b"tampered", sig)


def test_hmac_verify_malformed_header():
    assert not verify_signature("secret", "111", b"data", "invalid")


def test_generate_hmac_secret_length():
    s = generate_hmac_secret()
    assert len(s) == 64  # 32 bytes hex = 64 chars


# ---------------------------------------------------------------------------
# Unit tests: classify_response
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("code", [200, 201, 204])
def test_classify_response_2xx_success(code):
    assert classify_response(code) == "succeeded"


@pytest.mark.parametrize("code", [400, 401, 403, 404])
def test_classify_response_permanent_failure(code):
    assert classify_response(code) == "failed"


@pytest.mark.parametrize("code", [408, 429, 500, 502, 503, 504])
def test_classify_response_retry(code):
    assert classify_response(code) == "retry"


# ---------------------------------------------------------------------------
# Endpoint CRUD route tests
# ---------------------------------------------------------------------------


async def test_create_endpoint_returns_raw_secret(authed_client, ws):
    ep = _endpoint(ws.id)

    mock_db = AsyncMock()
    mock_db.add = MagicMock()
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock(side_effect=lambda e: None)

    async def _fake_session():
        yield mock_db

    import app.api.routes.webhook_endpoints as ep_module

    orig = ep_module.WebhookEndpoint
    ep_module.WebhookEndpoint = lambda **kwargs: ep
    app.dependency_overrides[get_session] = _fake_session
    try:
        resp = await authed_client.post(
            "/api/v1/webhook-endpoints",
            json={
                "name": "My Hook",
                "url": "https://example.com/hooks",
                "event_types": ["job.succeeded"],
            },
        )
    finally:
        ep_module.WebhookEndpoint = orig
        app.dependency_overrides.pop(get_session, None)

    assert resp.status_code == 201
    data = resp.json()
    # Secret must be the raw value (not masked) on creation
    assert data["secret"] == ep.secret
    assert not data["secret"].endswith("***")


async def test_list_endpoint_masks_secret(authed_client, ws):
    ep = _endpoint(ws.id)

    mock_db = AsyncMock()
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = [ep]
    mock_db.execute = AsyncMock(return_value=mock_result)

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        resp = await authed_client.get("/api/v1/webhook-endpoints")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["secret"] == "rf_whsec_***"


async def test_get_endpoint_masks_secret(authed_client, ws):
    ep = _endpoint(ws.id)

    mock_db = AsyncMock()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = ep
    mock_db.execute = AsyncMock(return_value=mock_result)

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        resp = await authed_client.get(f"/api/v1/webhook-endpoints/{ep.id}")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert resp.status_code == 200
    assert resp.json()["secret"] == "rf_whsec_***"


async def test_get_endpoint_404_wrong_workspace(authed_client, ws):
    mock_db = AsyncMock()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_db.execute = AsyncMock(return_value=mock_result)

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        resp = await authed_client.get(f"/api/v1/webhook-endpoints/{uuid.uuid4()}")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert resp.status_code == 404


async def test_delete_endpoint(authed_client, ws):
    ep = _endpoint(ws.id)

    mock_db = AsyncMock()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = ep
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.delete = AsyncMock()
    mock_db.commit = AsyncMock()

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        resp = await authed_client.delete(f"/api/v1/webhook-endpoints/{ep.id}")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert resp.status_code == 204


async def test_patch_endpoint(authed_client, ws):
    ep = _endpoint(ws.id)

    mock_db = AsyncMock()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = ep
    refresh_result = MagicMock()
    refresh_result.scalar_one_or_none.return_value = ep
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock(side_effect=lambda e: None)

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        resp = await authed_client.patch(
            f"/api/v1/webhook-endpoints/{ep.id}",
            json={"is_active": False},
        )
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert resp.status_code == 200
    assert ep.is_active is False


# ---------------------------------------------------------------------------
# Delivery service tests (mocked httpx)
# ---------------------------------------------------------------------------


async def test_deliver_webhook_success():
    """Successful 200 → delivery.status == succeeded."""
    from app.models.webhook import WebhookDelivery, WebhookEndpoint
    from app.services.webhook_delivery_service import deliver_webhook

    ep_id = uuid.uuid4()
    ws_id = uuid.uuid4()
    job_id = uuid.uuid4()
    delivery_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    endpoint = MagicMock(spec=WebhookEndpoint)
    endpoint.id = ep_id
    endpoint.url = "https://example.com/hook"
    endpoint.secret = "testsecret"
    endpoint.timeout_seconds = 10

    delivery = MagicMock(spec=WebhookDelivery)
    delivery.id = delivery_id
    delivery.endpoint_id = ep_id
    delivery.workspace_id = ws_id
    delivery.job_id = job_id
    delivery.event_type = "job.succeeded"
    delivery.payload_json = {"job_id": str(job_id)}
    delivery.attempt_count = 0
    delivery.max_attempts = 5
    delivery.status = "pending"
    delivery.next_attempt_at = now
    delivery.updated_at = now

    mock_db = AsyncMock()
    ep_result = MagicMock()
    ep_result.scalar_one.return_value = endpoint
    mock_db.execute = AsyncMock(return_value=ep_result)
    mock_db.add = MagicMock()
    mock_db.commit = AsyncMock()

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.text = "OK"

    with patch("httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.post = AsyncMock(return_value=mock_response)
        mock_client_cls.return_value = mock_client

        await deliver_webhook(delivery, mock_db)

    assert delivery.status == "succeeded"
    assert delivery.attempt_count == 1
    mock_db.add.assert_called_once()


async def test_deliver_webhook_500_retry():
    """500 response on first attempt → status = pending, count incremented."""
    from app.services.webhook_delivery_service import deliver_webhook

    ep_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    endpoint = MagicMock()
    endpoint.id = ep_id
    endpoint.url = "https://example.com/hook"
    endpoint.secret = "s"
    endpoint.timeout_seconds = 5

    delivery = MagicMock()
    delivery.id = uuid.uuid4()
    delivery.endpoint_id = ep_id
    delivery.event_type = "job.succeeded"
    delivery.payload_json = {"x": 1}
    delivery.attempt_count = 0
    delivery.max_attempts = 5
    delivery.status = "pending"
    delivery.next_attempt_at = now
    delivery.updated_at = now

    mock_db = AsyncMock()
    ep_result = MagicMock()
    ep_result.scalar_one.return_value = endpoint
    mock_db.execute = AsyncMock(return_value=ep_result)
    mock_db.add = MagicMock()
    mock_db.commit = AsyncMock()

    mock_response = MagicMock()
    mock_response.status_code = 500
    mock_response.text = "Server Error"

    with patch("httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.post = AsyncMock(return_value=mock_response)
        mock_client_cls.return_value = mock_client

        await deliver_webhook(delivery, mock_db)

    assert delivery.status == "pending"
    assert delivery.attempt_count == 1


async def test_deliver_webhook_400_permanent_failure():
    """400 response → status = failed, no retry."""
    from app.services.webhook_delivery_service import deliver_webhook

    ep_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    endpoint = MagicMock()
    endpoint.id = ep_id
    endpoint.url = "https://example.com/hook"
    endpoint.secret = "s"
    endpoint.timeout_seconds = 5

    delivery = MagicMock()
    delivery.id = uuid.uuid4()
    delivery.endpoint_id = ep_id
    delivery.event_type = "job.succeeded"
    delivery.payload_json = {"x": 1}
    delivery.attempt_count = 0
    delivery.max_attempts = 5
    delivery.status = "pending"
    delivery.next_attempt_at = now
    delivery.updated_at = now

    mock_db = AsyncMock()
    ep_result = MagicMock()
    ep_result.scalar_one.return_value = endpoint
    mock_db.execute = AsyncMock(return_value=ep_result)
    mock_db.add = MagicMock()
    mock_db.commit = AsyncMock()

    mock_response = MagicMock()
    mock_response.status_code = 400
    mock_response.text = "Bad Request"

    with patch("httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.post = AsyncMock(return_value=mock_response)
        mock_client_cls.return_value = mock_client

        await deliver_webhook(delivery, mock_db)

    assert delivery.status == "failed"


async def test_deliver_webhook_dead_letter_after_max_attempts():
    """Retryable failure at max_attempts → dead_letter."""
    from app.services.webhook_delivery_service import deliver_webhook

    ep_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    endpoint = MagicMock()
    endpoint.id = ep_id
    endpoint.url = "https://example.com/hook"
    endpoint.secret = "s"
    endpoint.timeout_seconds = 5

    delivery = MagicMock()
    delivery.id = uuid.uuid4()
    delivery.endpoint_id = ep_id
    delivery.event_type = "job.succeeded"
    delivery.payload_json = {"x": 1}
    delivery.attempt_count = 4  # one more will hit max_attempts=5
    delivery.max_attempts = 5
    delivery.status = "pending"
    delivery.next_attempt_at = now
    delivery.updated_at = now

    mock_db = AsyncMock()
    ep_result = MagicMock()
    ep_result.scalar_one.return_value = endpoint
    mock_db.execute = AsyncMock(return_value=ep_result)
    mock_db.add = MagicMock()
    mock_db.commit = AsyncMock()

    mock_response = MagicMock()
    mock_response.status_code = 503
    mock_response.text = "Unavailable"

    with patch("httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.post = AsyncMock(return_value=mock_response)
        mock_client_cls.return_value = mock_client

        await deliver_webhook(delivery, mock_db)

    assert delivery.status == "dead_letter"
    assert delivery.attempt_count == 5


# ---------------------------------------------------------------------------
# Delivery list / detail / attempts route tests
# ---------------------------------------------------------------------------


async def test_list_deliveries_workspace_scoped(authed_client, ws):
    job_id = uuid.uuid4()
    ep_id = uuid.uuid4()
    d = _delivery(ws.id, ep_id, job_id)

    mock_db = AsyncMock()
    count_result = MagicMock()
    count_result.scalar_one.return_value = 1
    items_result = MagicMock()
    items_result.scalars.return_value.all.return_value = [d]

    # Return count result first, then items result
    mock_db.execute = AsyncMock(side_effect=[count_result, items_result])

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        resp = await authed_client.get("/api/v1/webhook-deliveries")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 1
    assert data["items"][0]["workspace_id"] == str(ws.id)


async def test_get_delivery_404_wrong_workspace(authed_client, ws):
    mock_db = AsyncMock()
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_db.execute = AsyncMock(return_value=mock_result)

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        resp = await authed_client.get(f"/api/v1/webhook-deliveries/{uuid.uuid4()}")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert resp.status_code == 404


async def test_list_attempts_returns_attempts(authed_client, ws):
    job_id = uuid.uuid4()
    ep_id = uuid.uuid4()
    d = _delivery(ws.id, ep_id, job_id)
    now = datetime.now(timezone.utc)

    attempt = SimpleNamespace(
        id=uuid.uuid4(),
        delivery_id=d.id,
        attempt_number=1,
        request_url="https://example.com/hook",
        request_headers_json={"Content-Type": "application/json"},
        request_body_hash="abc123",
        response_status_code=200,
        response_body_preview="OK",
        error_message=None,
        latency_ms=42,
        created_at=now,
    )

    mock_db = AsyncMock()
    delivery_result = MagicMock()
    delivery_result.scalar_one_or_none.return_value = d
    attempts_result = MagicMock()
    attempts_result.scalars.return_value.all.return_value = [attempt]
    mock_db.execute = AsyncMock(side_effect=[delivery_result, attempts_result])

    async def _fake_session():
        yield mock_db

    app.dependency_overrides[get_session] = _fake_session
    try:
        resp = await authed_client.get(f"/api/v1/webhook-deliveries/{d.id}/attempts")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["attempt_number"] == 1
    assert data[0]["latency_ms"] == 42


# ---------------------------------------------------------------------------
# Mock receiver HMAC tests
# ---------------------------------------------------------------------------


async def test_mock_receiver_valid_signature():
    from mock_receiver.app import app as receiver_app

    secret = "testsecret123"
    body = json.dumps({"hello": "world"}).encode()
    timestamp = str(int(time.time()))
    payload = timestamp.encode() + b"." + body
    sig = "sha256=" + hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()

    with patch.dict("os.environ", {"MOCK_RECEIVER_SECRET": secret}):
        import mock_receiver.app as recv_module

        recv_module._SECRET = secret
        async with AsyncClient(
            transport=ASGITransport(app=receiver_app), base_url="http://test"
        ) as c:
            resp = await c.post(
                "/webhooks/job.succeeded",
                content=body,
                headers={
                    "Content-Type": "application/json",
                    "X-ReliableFlow-Signature": sig,
                    "X-ReliableFlow-Timestamp": timestamp,
                    "X-ReliableFlow-Delivery-Id": "test-id",
                },
            )
        recv_module._SECRET = ""

    assert resp.status_code == 200


# ---------------------------------------------------------------------------
# Worker → delivery wiring
# ---------------------------------------------------------------------------


async def test_process_job_once_success_creates_delivery():
    """Successful job → create_deliveries_for_job is called once."""
    from unittest.mock import AsyncMock, MagicMock, patch
    from app.services.worker import process_job_once, WorkerConfig

    config = WorkerConfig(worker_id="test-worker")
    job_id = uuid.uuid4()
    ws_id = uuid.uuid4()

    mock_job = MagicMock()
    mock_job.id = job_id
    mock_job.workspace_id = ws_id
    mock_job.job_type = "email.mock_send"
    mock_job.status = "running"
    mock_job.attempt_count = 1
    mock_job.max_attempts = 5
    mock_job.payload = {}
    mock_job.locked_by = None
    mock_job.locked_until = None

    mock_attempt = MagicMock()

    mock_db = AsyncMock()
    mock_db.add = MagicMock()
    mock_db.flush = AsyncMock()
    mock_db.commit = AsyncMock()

    with (
        patch("app.services.worker.claim_next_job", return_value=mock_job),
        patch("app.services.worker.JobAttempt", return_value=mock_attempt),
        patch("app.services.worker.apply_transition"),
        patch(
            "app.services.worker.create_deliveries_for_job", new_callable=AsyncMock
        ) as mock_create,
    ):
        mock_create.return_value = []
        result = await process_job_once(mock_db, config)

    assert result is mock_job
    mock_create.assert_called_once()
    call_kwargs = mock_create.call_args
    assert call_kwargs.args[0] == str(job_id)
    assert call_kwargs.args[1] == str(ws_id)
    assert call_kwargs.args[2] == "job.succeeded"
    payload = call_kwargs.args[3]
    assert payload["job_id"] == str(job_id)
    assert payload["workspace_id"] == str(ws_id)
    assert payload["job_type"] == "email.mock_send"
    assert payload["status"] == "succeeded"
    assert "payload" in payload


# ---------------------------------------------------------------------------
# Service: endpoint filtering
# ---------------------------------------------------------------------------


async def test_create_deliveries_filters_by_active_workspace_and_event():
    """Only active endpoints in same workspace with matching event_type get a delivery."""
    from app.services.webhook_delivery_service import create_deliveries_for_job
    from app.models.webhook import WebhookEndpoint

    ws_id = str(uuid.uuid4())
    other_ws_id = str(uuid.uuid4())
    job_id = str(uuid.uuid4())

    def _ep(ws, active, events):
        ep = MagicMock(spec=WebhookEndpoint)
        ep.workspace_id = ws
        ep.is_active = active
        ep.event_types = events
        ep.max_attempts = 5
        ep.id = uuid.uuid4()
        return ep

    ep_match = _ep(ws_id, True, ["job.succeeded"])  # should get delivery
    _ep(ws_id, False, ["job.succeeded"])  # filtered: inactive at DB level
    ep_wrong_event = _ep(ws_id, True, ["job.failed"])  # filtered: event mismatch in Python
    _ep(other_ws_id, True, ["job.succeeded"])  # not returned by query (different workspace)

    mock_db = AsyncMock()
    mock_result = MagicMock()
    # DB query filters workspace_id and is_active=True; ep_inactive excluded at DB level, so
    # mock returns only the two active-in-workspace endpoints.
    mock_result.scalars.return_value.all.return_value = [ep_match, ep_wrong_event]
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.add = MagicMock()

    deliveries = await create_deliveries_for_job(
        job_id, ws_id, "job.succeeded", {"job_id": job_id}, mock_db
    )

    # Verify the SQL query included workspace_id and is_active filters
    query_str = str(mock_db.execute.call_args.args[0]).lower()
    assert "workspace_id" in query_str
    assert "is_active" in query_str

    # Event-type filtering happens in Python: ep_wrong_event is excluded even though DB returned it
    assert len(deliveries) == 1
    assert deliveries[0].endpoint_id == ep_match.id

    # Confirm no commit was issued — caller owns the transaction
    mock_db.commit.assert_not_called()


# ---------------------------------------------------------------------------
# Retry-After for 429
# ---------------------------------------------------------------------------


async def test_deliver_webhook_429_uses_retry_after_header():
    """429 with numeric Retry-After header → next_attempt_at set from header, not backoff."""
    from app.services.webhook_delivery_service import deliver_webhook
    from datetime import timezone

    ep_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    endpoint = MagicMock()
    endpoint.id = ep_id
    endpoint.url = "https://example.com/hook"
    endpoint.secret = "s"
    endpoint.timeout_seconds = 5

    delivery = MagicMock()
    delivery.id = uuid.uuid4()
    delivery.endpoint_id = ep_id
    delivery.event_type = "job.succeeded"
    delivery.payload_json = {"x": 1}
    delivery.attempt_count = 0
    delivery.max_attempts = 5
    delivery.status = "pending"
    delivery.next_attempt_at = now
    delivery.updated_at = now

    mock_db = AsyncMock()
    ep_result = MagicMock()
    ep_result.scalar_one.return_value = endpoint
    mock_db.execute = AsyncMock(return_value=ep_result)
    mock_db.add = MagicMock()
    mock_db.commit = AsyncMock()

    mock_response = MagicMock()
    mock_response.status_code = 429
    mock_response.text = "Too Many Requests"
    mock_response.headers = {"Retry-After": "120"}

    before = datetime.now(timezone.utc)

    with patch("httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.post = AsyncMock(return_value=mock_response)
        mock_client_cls.return_value = mock_client

        await deliver_webhook(delivery, mock_db)

    assert delivery.status == "pending"
    # next_attempt_at should be ~120s from now (at least 100s, at most 200s)
    delta = (delivery.next_attempt_at - before).total_seconds()
    assert 100 <= delta <= 200, f"Expected ~120s delay, got {delta}s"


# ---------------------------------------------------------------------------
# Attempt-history proof
# ---------------------------------------------------------------------------


async def test_deliver_webhook_records_attempt_fields():
    """deliver_webhook records body hash, response_status_code, capped preview, and headers."""
    from app.services.webhook_delivery_service import deliver_webhook, _sha256_hex
    import json as _json

    ep_id = uuid.uuid4()
    now = datetime.now(timezone.utc)
    job_id = uuid.uuid4()

    endpoint = MagicMock()
    endpoint.id = ep_id
    endpoint.url = "https://example.com/hook"
    endpoint.secret = "testsecret"
    endpoint.timeout_seconds = 10

    payload = {"job_id": str(job_id)}
    body_bytes = _json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()
    expected_hash = _sha256_hex(body_bytes)

    delivery = MagicMock()
    delivery.id = uuid.uuid4()
    delivery.endpoint_id = ep_id
    delivery.event_type = "job.succeeded"
    delivery.payload_json = payload
    delivery.attempt_count = 0
    delivery.max_attempts = 5
    delivery.status = "pending"
    delivery.next_attempt_at = now
    delivery.updated_at = now

    captured_attempts = []

    mock_db = AsyncMock()
    ep_result = MagicMock()
    ep_result.scalar_one.return_value = endpoint
    mock_db.execute = AsyncMock(return_value=ep_result)
    mock_db.add = MagicMock(side_effect=lambda obj: captured_attempts.append(obj))
    mock_db.commit = AsyncMock()

    long_response = "x" * 1000
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.text = long_response

    with patch("httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.post = AsyncMock(return_value=mock_response)
        mock_client_cls.return_value = mock_client

        await deliver_webhook(delivery, mock_db)

    assert len(captured_attempts) == 1
    att = captured_attempts[0]
    assert att.request_body_hash == expected_hash
    assert att.response_status_code == 200
    assert len(att.response_body_preview) == 500  # capped at 500
    assert "Content-Type" in att.request_headers_json
    assert "X-ReliableFlow-Event" in att.request_headers_json


# ---------------------------------------------------------------------------
# Delivery log-field observability tests
# ---------------------------------------------------------------------------


def _make_delivery_and_endpoint():
    ep_id = uuid.uuid4()
    job_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    endpoint = MagicMock()
    endpoint.id = ep_id
    endpoint.url = "https://example.com/hook"
    endpoint.secret = "testsecret"
    endpoint.timeout_seconds = 10

    delivery = MagicMock()
    delivery.id = uuid.uuid4()
    delivery.endpoint_id = ep_id
    delivery.job_id = job_id
    delivery.event_type = "job.succeeded"
    delivery.payload_json = {"job_id": str(job_id), "secret": "should-never-appear"}
    delivery.attempt_count = 0
    delivery.max_attempts = 5
    delivery.status = "pending"
    delivery.next_attempt_at = now
    delivery.updated_at = now

    mock_db = AsyncMock()
    ep_result = MagicMock()
    ep_result.scalar_one.return_value = endpoint
    mock_db.execute = AsyncMock(return_value=ep_result)
    mock_db.add = MagicMock()
    mock_db.commit = AsyncMock()

    return delivery, mock_db


async def test_deliver_webhook_logs_delivery_id_and_job_id(caplog):
    """deliver_webhook emits delivery_id and job_id in structured log fields."""
    import logging
    from app.services.webhook_delivery_service import deliver_webhook

    delivery, mock_db = _make_delivery_and_endpoint()
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.text = "OK"

    with patch("httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.post = AsyncMock(return_value=mock_response)
        mock_client_cls.return_value = mock_client

        with caplog.at_level(logging.INFO, logger="app.services.webhook_delivery_service"):
            await deliver_webhook(delivery, mock_db)

    succeeded = next(
        (r for r in caplog.records if r.getMessage() == "webhook_delivery_succeeded"), None
    )
    assert succeeded is not None
    assert succeeded.delivery_id == str(delivery.id)
    assert succeeded.job_id == str(delivery.job_id)


async def test_deliver_webhook_logs_no_payload_body_secret(caplog):
    """deliver_webhook log records must not contain payload, body, or secret fields."""
    import logging
    from app.services.webhook_delivery_service import deliver_webhook

    delivery, mock_db = _make_delivery_and_endpoint()
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.text = "OK"

    with patch("httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.post = AsyncMock(return_value=mock_response)
        mock_client_cls.return_value = mock_client

        with caplog.at_level(logging.INFO, logger="app.services.webhook_delivery_service"):
            await deliver_webhook(delivery, mock_db)

    for record in caplog.records:
        assert not hasattr(record, "payload"), "log record must not expose payload"
        assert not hasattr(record, "body"), "log record must not expose body"
        assert not hasattr(record, "secret"), "log record must not expose secret"


async def test_webhook_timeout_retry():
    """httpx.TimeoutException during delivery → status stays pending (retry), error recorded."""
    import httpx as _httpx
    from app.services.webhook_delivery_service import deliver_webhook

    ep_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    endpoint = MagicMock()
    endpoint.id = ep_id
    endpoint.url = "https://example.com/hook"
    endpoint.secret = "s"
    endpoint.timeout_seconds = 5

    delivery = MagicMock()
    delivery.id = uuid.uuid4()
    delivery.endpoint_id = ep_id
    delivery.job_id = uuid.uuid4()
    delivery.event_type = "job.succeeded"
    delivery.payload_json = {"x": 1}
    delivery.attempt_count = 0
    delivery.max_attempts = 5
    delivery.status = "pending"
    delivery.next_attempt_at = now
    delivery.updated_at = now

    mock_db = AsyncMock()
    ep_result = MagicMock()
    ep_result.scalar_one.return_value = endpoint
    mock_db.execute = AsyncMock(return_value=ep_result)
    captured_attempts: list = []
    mock_db.add = MagicMock(side_effect=lambda obj: captured_attempts.append(obj))
    mock_db.commit = AsyncMock()

    with patch("httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.post = AsyncMock(side_effect=_httpx.TimeoutException("timed out"))
        mock_client_cls.return_value = mock_client

        await deliver_webhook(delivery, mock_db)

    assert delivery.status == "pending", "timeout must keep delivery in pending (retry)"
    assert delivery.attempt_count == 1
    assert len(captured_attempts) == 1
    att = captured_attempts[0]
    assert att.error_message is not None
    assert att.response_status_code is None


async def test_mock_receiver_invalid_signature():
    from mock_receiver.app import app as receiver_app

    secret = "testsecret123"
    body = json.dumps({"hello": "world"}).encode()
    timestamp = str(int(time.time()))

    with patch.dict("os.environ", {"MOCK_RECEIVER_SECRET": secret}):
        import mock_receiver.app as recv_module

        recv_module._SECRET = secret
        async with AsyncClient(
            transport=ASGITransport(app=receiver_app), base_url="http://test"
        ) as c:
            resp = await c.post(
                "/webhooks/job.succeeded",
                content=body,
                headers={
                    "Content-Type": "application/json",
                    "X-ReliableFlow-Signature": "sha256=invalidsig",
                    "X-ReliableFlow-Timestamp": timestamp,
                    "X-ReliableFlow-Delivery-Id": "test-id",
                },
            )
        recv_module._SECRET = ""

    assert resp.status_code == 400
