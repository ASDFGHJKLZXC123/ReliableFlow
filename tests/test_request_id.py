import json
import logging

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.core.request_context import get_request_id
from app.core.logging import JsonFormatter, log_event


@pytest.mark.anyio
async def test_generated_request_id_starts_req():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/health")
    rid = response.headers.get("X-Request-ID", "")
    assert rid.startswith("req_"), f"Expected req_ prefix, got: {rid!r}"


@pytest.mark.anyio
async def test_incoming_request_id_echoed():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/health", headers={"X-Request-ID": "req_custom123"})
    assert response.headers.get("X-Request-ID") == "req_custom123"


@pytest.mark.anyio
async def test_request_id_not_leaked_after_request():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        await client.get("/health")
    assert get_request_id() is None


def _capture_log(event: str, **fields) -> dict:
    records = []

    class _Handler(logging.Handler):
        def emit(self, record):
            records.append(record)

    handler = _Handler()
    formatter = JsonFormatter()
    handler.setFormatter(formatter)
    logger = logging.getLogger("test_request_id_logger")
    logger.addHandler(handler)
    logger.setLevel(logging.DEBUG)
    try:
        log_event(logger, event, **fields)
    finally:
        logger.removeHandler(handler)

    assert records, "No log records captured"
    return json.loads(formatter.format(records[0]))


_SENSITIVE_KEYS = [
    "api_key",
    "authorization",
    "secret",
    "token",
    "payload",
    "request_body",
    "body",
    "password",
]


@pytest.mark.parametrize("key", _SENSITIVE_KEYS)
def test_log_event_redacts_sensitive_field(key: str):
    data = _capture_log("test_event", **{key: "SHOULD_BE_GONE"})
    fields = data.get("fields", {})
    assert key not in fields, f"Sensitive key {key!r} leaked into log output"
    assert "SHOULD_BE_GONE" not in json.dumps(data)


def test_log_event_includes_request_id():
    from app.core.request_context import set_request_id, reset_request_id

    token = set_request_id("req_testid")
    try:
        data = _capture_log("test_event", method="GET")
        assert data.get("request_id") == "req_testid"
    finally:
        reset_request_id(token)
