from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_workspace
from app.db.session import get_session
from app.models.webhook import WebhookDelivery, WebhookDeliveryAttempt
from app.models.workspace import Workspace
from app.schemas.webhook import (
    WebhookDeliveryAttemptRead,
    WebhookDeliveryListRead,
    WebhookDeliveryRead,
)

router = APIRouter(prefix="/api/v1/webhook-deliveries", tags=["webhook-deliveries"])


@router.get("", response_model=WebhookDeliveryListRead)
async def list_deliveries(
    workspace: Workspace = Depends(require_workspace),
    db: AsyncSession = Depends(get_session),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    status: str | None = Query(default=None),
) -> WebhookDeliveryListRead:
    filters = [WebhookDelivery.workspace_id == workspace.id]
    if status is not None:
        filters.append(WebhookDelivery.status == status)

    total = (
        await db.execute(select(func.count()).select_from(WebhookDelivery).where(*filters))
    ).scalar_one()
    rows = list(
        (
            await db.execute(
                select(WebhookDelivery)
                .where(*filters)
                .order_by(WebhookDelivery.created_at.desc())
                .limit(limit)
                .offset(offset)
            )
        )
        .scalars()
        .all()
    )
    return WebhookDeliveryListRead(
        items=[WebhookDeliveryRead.model_validate(r) for r in rows], total=total
    )


@router.get("/{delivery_id}", response_model=WebhookDeliveryRead)
async def get_delivery(
    delivery_id: uuid.UUID,
    workspace: Workspace = Depends(require_workspace),
    db: AsyncSession = Depends(get_session),
) -> WebhookDeliveryRead:
    d = await _get_or_404(delivery_id, workspace.id, db)
    return WebhookDeliveryRead.model_validate(d)


@router.get("/{delivery_id}/attempts", response_model=list[WebhookDeliveryAttemptRead])
async def list_attempts(
    delivery_id: uuid.UUID,
    workspace: Workspace = Depends(require_workspace),
    db: AsyncSession = Depends(get_session),
) -> list[WebhookDeliveryAttemptRead]:
    await _get_or_404(delivery_id, workspace.id, db)
    rows = list(
        (
            await db.execute(
                select(WebhookDeliveryAttempt)
                .where(WebhookDeliveryAttempt.delivery_id == delivery_id)
                .order_by(WebhookDeliveryAttempt.attempt_number)
            )
        )
        .scalars()
        .all()
    )
    return [WebhookDeliveryAttemptRead.model_validate(r) for r in rows]


async def _get_or_404(
    delivery_id: uuid.UUID, workspace_id: uuid.UUID, db: AsyncSession
) -> WebhookDelivery:
    result = await db.execute(
        select(WebhookDelivery).where(
            WebhookDelivery.id == delivery_id,
            WebhookDelivery.workspace_id == workspace_id,
        )
    )
    d = result.scalar_one_or_none()
    if d is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Webhook delivery not found"
        )
    return d
