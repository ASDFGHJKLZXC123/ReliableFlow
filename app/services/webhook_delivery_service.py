from __future__ import annotations

import hashlib
import hmac
import json
import logging
import random
import time
from datetime import datetime, timedelta, timezone
from typing import Literal

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import log_event
from app.models.webhook import WebhookDelivery, WebhookDeliveryAttempt

logger = logging.getLogger(__name__)


_PERMANENT_FAILURE_CODES = {400, 401, 403, 404}
_RETRY_CODES = {408, 429, 500, 502, 503, 504}

DeliveryStatus = Literal["pending", "sending", "succeeded", "failed", "dead_letter"]


def generate_hmac_secret() -> str:
    import secrets

    return secrets.token_hex(32)


def sign_payload(secret: str, timestamp: str, body: bytes) -> str:
    payload = timestamp.encode() + b"." + body
    sig = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
    return "sha256=" + sig


def verify_signature(secret: str, timestamp: str, body: bytes, header_value: str) -> bool:
    expected = sign_payload(secret, timestamp, body)
    return hmac.compare_digest(expected, header_value)


def _sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def classify_response(status_code: int) -> Literal["succeeded", "failed", "retry"]:
    if 200 <= status_code < 300:
        return "succeeded"
    if status_code in _PERMANENT_FAILURE_CODES:
        return "failed"
    return "retry"


def classify_exception(exc: Exception) -> Literal["retry"]:
    return "retry"


def _next_attempt_at(attempt: int) -> datetime:
    base_seconds = min(30 * (2 ** (attempt - 1)), 900)
    jitter = random.randint(0, 30)
    return datetime.now(timezone.utc) + timedelta(seconds=base_seconds + jitter)


async def deliver_webhook(delivery: WebhookDelivery, db: AsyncSession) -> None:
    from app.models.webhook import WebhookEndpoint
    from sqlalchemy import select

    endpoint_result = await db.execute(
        select(WebhookEndpoint).where(WebhookEndpoint.id == delivery.endpoint_id)
    )
    endpoint = endpoint_result.scalar_one()

    body_dict = delivery.payload_json
    body_bytes = json.dumps(body_dict, separators=(",", ":"), sort_keys=True).encode()
    timestamp = str(int(time.time()))
    signature = sign_payload(endpoint.secret, timestamp, body_bytes)
    body_hash = _sha256_hex(body_bytes)

    headers = {
        "Content-Type": "application/json",
        "X-ReliableFlow-Event": delivery.event_type,
        "X-ReliableFlow-Delivery-Id": str(delivery.id),
        "X-ReliableFlow-Timestamp": timestamp,
        "X-ReliableFlow-Signature": signature,
    }

    # stored_headers includes delivery metadata and signature (HMAC hash, not the raw secret); safe to store
    stored_headers = {k: v for k, v in headers.items()}

    delivery.status = "sending"
    await db.commit()

    attempt_number = delivery.attempt_count + 1
    log_event(
        logger,
        "webhook_delivery_attempt_started",
        delivery_id=str(delivery.id),
        job_id=str(delivery.job_id) if delivery.job_id else None,
        attempt_number=attempt_number,
    )
    start_ms = int(time.monotonic() * 1000)
    response_status: int | None = None
    response_preview: str | None = None
    error_msg: str | None = None
    resp = None

    try:
        async with httpx.AsyncClient(timeout=endpoint.timeout_seconds) as client:
            resp = await client.post(endpoint.url, content=body_bytes, headers=headers)
        response_status = resp.status_code
        response_preview = resp.text[:500] if resp.text else None
        outcome = classify_response(resp.status_code)
    except (httpx.TimeoutException, httpx.RequestError) as exc:
        error_msg = str(exc)
        outcome = "retry"

    latency_ms = int(time.monotonic() * 1000) - start_ms

    attempt = WebhookDeliveryAttempt(
        delivery_id=delivery.id,
        attempt_number=attempt_number,
        request_url=endpoint.url,
        request_headers_json=stored_headers,
        request_body_hash=body_hash,
        response_status_code=response_status,
        response_body_preview=response_preview,
        error_message=error_msg,
        latency_ms=latency_ms,
    )
    db.add(attempt)

    delivery.attempt_count = attempt_number

    _delivery_id = str(delivery.id)
    _job_id = str(delivery.job_id) if delivery.job_id else None

    if outcome == "succeeded":
        delivery.status = "succeeded"
        log_event(
            logger,
            "webhook_delivery_succeeded",
            delivery_id=_delivery_id,
            job_id=_job_id,
            attempt_number=attempt_number,
            latency_ms=latency_ms,
            response_status=response_status,
        )
    elif outcome == "failed":
        delivery.status = "failed"
        log_event(
            logger,
            "webhook_delivery_failed",
            level=logging.WARNING,
            delivery_id=_delivery_id,
            job_id=_job_id,
            attempt_number=attempt_number,
            latency_ms=latency_ms,
            response_status=response_status,
            error=error_msg,
        )
    else:  # retry
        if delivery.attempt_count >= delivery.max_attempts:
            delivery.status = "dead_letter"
            log_event(
                logger,
                "webhook_delivery_dead_lettered",
                level=logging.WARNING,
                delivery_id=_delivery_id,
                job_id=_job_id,
                attempt_number=attempt_number,
                latency_ms=latency_ms,
                error=error_msg,
            )
        else:
            delivery.status = "pending"
            retry_after_secs: int | None = None
            if response_status == 429:
                ra_header = None
                try:
                    ra_header = resp.headers.get("Retry-After")
                except Exception:
                    pass
                if ra_header is not None:
                    try:
                        retry_after_secs = int(ra_header)
                    except (ValueError, TypeError):
                        pass
            if retry_after_secs is not None:
                delivery.next_attempt_at = datetime.now(timezone.utc) + timedelta(
                    seconds=retry_after_secs
                )
            else:
                delivery.next_attempt_at = _next_attempt_at(delivery.attempt_count)
            log_event(
                logger,
                "webhook_delivery_retry_scheduled",
                delivery_id=_delivery_id,
                job_id=_job_id,
                attempt_number=attempt_number,
                latency_ms=latency_ms,
                error=error_msg,
            )

    delivery.updated_at = datetime.now(timezone.utc)
    await db.commit()


async def create_deliveries_for_job(
    job_id: str,
    workspace_id: str,
    event_type: str,
    payload: dict,
    db: AsyncSession,
) -> list[WebhookDelivery]:
    from app.models.webhook import WebhookEndpoint
    from sqlalchemy import select

    endpoints_result = await db.execute(
        select(WebhookEndpoint).where(
            WebhookEndpoint.workspace_id == workspace_id,
            WebhookEndpoint.is_active == True,  # noqa: E712
        )
    )
    endpoints = list(endpoints_result.scalars().all())

    deliveries = []
    now = datetime.now(timezone.utc)
    for ep in endpoints:
        if event_type in (ep.event_types or []):
            d = WebhookDelivery(
                workspace_id=workspace_id,
                job_id=job_id,
                endpoint_id=ep.id,
                event_type=event_type,
                status="pending",
                payload_json=payload,
                next_attempt_at=now,
                attempt_count=0,
                max_attempts=ep.max_attempts,
            )
            db.add(d)
            deliveries.append(d)

    return deliveries
