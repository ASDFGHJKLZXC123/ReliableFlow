from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_workspace
from app.core.config import settings
from app.db.session import get_session
from app.models.webhook import WebhookEndpoint
from app.models.workspace import Workspace
from app.schemas.webhook import (
    WebhookEndpointCreate,
    WebhookEndpointCreated,
    WebhookEndpointRead,
    WebhookEndpointUpdate,
)
from app.services.webhook_delivery_service import generate_hmac_secret

router = APIRouter(prefix="/api/v1/webhook-endpoints", tags=["webhook-endpoints"])

_LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1", "0.0.0.0"}


def _check_url(url: str) -> None:
    from urllib.parse import urlparse

    parsed = urlparse(url)
    env = settings.reliableflow_env.lower()
    if env not in ("test", "dev", "development") and parsed.hostname in _LOOPBACK_HOSTS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Loopback URLs are not allowed"
        )


def _mask_secret() -> str:
    return "rf_whsec_***"


def _endpoint_read(ep: WebhookEndpoint, *, raw_secret: bool = False) -> WebhookEndpointRead:
    return WebhookEndpointRead(
        id=ep.id,
        workspace_id=ep.workspace_id,
        name=ep.name,
        url=ep.url,
        secret=ep.secret if raw_secret else _mask_secret(),
        event_types=ep.event_types,
        is_active=ep.is_active,
        max_attempts=ep.max_attempts,
        timeout_seconds=ep.timeout_seconds,
        created_at=ep.created_at,
        updated_at=ep.updated_at,
    )


@router.post("", response_model=WebhookEndpointCreated, status_code=status.HTTP_201_CREATED)
async def create_endpoint(
    body: WebhookEndpointCreate,
    workspace: Workspace = Depends(require_workspace),
    db: AsyncSession = Depends(get_session),
) -> WebhookEndpointCreated:
    _check_url(body.url)
    secret = generate_hmac_secret()
    ep = WebhookEndpoint(
        workspace_id=workspace.id,
        name=body.name,
        url=body.url,
        secret=secret,
        event_types=body.event_types,
        is_active=body.is_active,
        max_attempts=body.max_attempts,
        timeout_seconds=body.timeout_seconds,
    )
    db.add(ep)
    await db.commit()
    await db.refresh(ep)
    return WebhookEndpointCreated(**_endpoint_read(ep, raw_secret=True).model_dump())


@router.get("", response_model=list[WebhookEndpointRead])
async def list_endpoints(
    workspace: Workspace = Depends(require_workspace),
    db: AsyncSession = Depends(get_session),
) -> list[WebhookEndpointRead]:
    result = await db.execute(
        select(WebhookEndpoint)
        .where(WebhookEndpoint.workspace_id == workspace.id)
        .order_by(WebhookEndpoint.created_at.desc())
    )
    endpoints = list(result.scalars().all())
    return [_endpoint_read(ep) for ep in endpoints]


@router.get("/{endpoint_id}", response_model=WebhookEndpointRead)
async def get_endpoint(
    endpoint_id: uuid.UUID,
    workspace: Workspace = Depends(require_workspace),
    db: AsyncSession = Depends(get_session),
) -> WebhookEndpointRead:
    ep = await _get_or_404(endpoint_id, workspace.id, db)
    return _endpoint_read(ep)


@router.patch("/{endpoint_id}", response_model=WebhookEndpointRead)
async def update_endpoint(
    endpoint_id: uuid.UUID,
    body: WebhookEndpointUpdate,
    workspace: Workspace = Depends(require_workspace),
    db: AsyncSession = Depends(get_session),
) -> WebhookEndpointRead:
    ep = await _get_or_404(endpoint_id, workspace.id, db)
    if body.url is not None:
        _check_url(body.url)
        ep.url = body.url
    if body.name is not None:
        ep.name = body.name
    if body.event_types is not None:
        ep.event_types = body.event_types
    if body.is_active is not None:
        ep.is_active = body.is_active
    if body.max_attempts is not None:
        ep.max_attempts = body.max_attempts
    if body.timeout_seconds is not None:
        ep.timeout_seconds = body.timeout_seconds
    ep.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(ep)
    return _endpoint_read(ep)


@router.delete("/{endpoint_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_endpoint(
    endpoint_id: uuid.UUID,
    workspace: Workspace = Depends(require_workspace),
    db: AsyncSession = Depends(get_session),
) -> None:
    ep = await _get_or_404(endpoint_id, workspace.id, db)
    await db.delete(ep)
    await db.commit()


@router.post("/{endpoint_id}/test", response_model=dict)
async def test_endpoint(
    endpoint_id: uuid.UUID,
    workspace: Workspace = Depends(require_workspace),
    db: AsyncSession = Depends(get_session),
) -> dict:
    ep = await _get_or_404(endpoint_id, workspace.id, db)
    import json
    import time
    from app.services.webhook_delivery_service import sign_payload
    import httpx

    body_dict = {"event": "webhook.test", "endpoint_id": str(ep.id)}
    body_bytes = json.dumps(body_dict, separators=(",", ":"), sort_keys=True).encode()
    timestamp = str(int(time.time()))
    signature = sign_payload(ep.secret, timestamp, body_bytes)
    headers = {
        "Content-Type": "application/json",
        "X-ReliableFlow-Event": "webhook.test",
        "X-ReliableFlow-Delivery-Id": "test",
        "X-ReliableFlow-Timestamp": timestamp,
        "X-ReliableFlow-Signature": signature,
    }
    try:
        async with httpx.AsyncClient(timeout=ep.timeout_seconds) as client:
            resp = await client.post(ep.url, content=body_bytes, headers=headers)
        return {
            "success": True,
            "status_code": resp.status_code,
            "response_preview": resp.text[:200],
        }
    except Exception as exc:
        return {"success": False, "error": str(exc)}


async def _get_or_404(
    endpoint_id: uuid.UUID, workspace_id: uuid.UUID, db: AsyncSession
) -> WebhookEndpoint:
    result = await db.execute(
        select(WebhookEndpoint).where(
            WebhookEndpoint.id == endpoint_id,
            WebhookEndpoint.workspace_id == workspace_id,
        )
    )
    ep = result.scalar_one_or_none()
    if ep is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Webhook endpoint not found"
        )
    return ep
