import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_workspace
from app.db.session import get_session
from app.models.job import Job, JobStatus
from app.models.webhook import WebhookDelivery
from app.models.workspace import Workspace
from app.schemas.job import JobListRead, JobRead
from app.schemas.webhook import WebhookDeliveryListRead, WebhookDeliveryRead
from app.services.audit_service import write_audit_event
from app.services.transitions import InvalidTransitionError, apply_transition

router = APIRouter(prefix="/api/v1/dead-letter", tags=["dead-letter"])


@router.get("/jobs", response_model=JobListRead)
async def list_dead_letter_jobs(
    workspace: Workspace = Depends(require_workspace),
    db: AsyncSession = Depends(get_session),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> JobListRead:
    count_result = await db.execute(
        select(func.count())
        .select_from(Job)
        .where(
            Job.workspace_id == workspace.id,
            Job.status == JobStatus.dead_letter,
        )
    )
    total = count_result.scalar_one()

    jobs_result = await db.execute(
        select(Job)
        .where(Job.workspace_id == workspace.id, Job.status == JobStatus.dead_letter)
        .order_by(Job.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    jobs = list(jobs_result.scalars().all())
    return JobListRead(items=[JobRead.model_validate(j) for j in jobs], total=total)


@router.post("/jobs/{job_id}/replay", response_model=JobRead)
async def replay_dead_letter_job(
    job_id: uuid.UUID,
    workspace: Workspace = Depends(require_workspace),
    db: AsyncSession = Depends(get_session),
) -> JobRead:
    result = await db.execute(select(Job).where(Job.id == job_id, Job.workspace_id == workspace.id))
    job = result.scalar_one_or_none()
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")

    try:
        apply_transition(job, JobStatus.pending)
    except InvalidTransitionError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Job with status {job.status!r} cannot be replayed",
        )

    await write_audit_event(
        db,
        workspace_id=workspace.id,
        actor_type="api_key",
        actor_id=None,
        event_type="dead_letter_job_replayed",
        entity_type="job",
        entity_id=job.id,
    )
    await db.commit()
    await db.refresh(job)
    return JobRead.model_validate(job)


@router.get("/webhooks", response_model=WebhookDeliveryListRead)
async def list_dead_letter_webhooks(
    workspace: Workspace = Depends(require_workspace),
    db: AsyncSession = Depends(get_session),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> WebhookDeliveryListRead:
    count_result = await db.execute(
        select(func.count())
        .select_from(WebhookDelivery)
        .where(
            WebhookDelivery.workspace_id == workspace.id,
            WebhookDelivery.status == "dead_letter",
        )
    )
    total = count_result.scalar_one()

    deliveries_result = await db.execute(
        select(WebhookDelivery)
        .where(
            WebhookDelivery.workspace_id == workspace.id,
            WebhookDelivery.status == "dead_letter",
        )
        .order_by(WebhookDelivery.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    deliveries = list(deliveries_result.scalars().all())
    return WebhookDeliveryListRead(
        items=[WebhookDeliveryRead.model_validate(d) for d in deliveries],
        total=total,
    )


@router.post("/webhooks/{delivery_id}/replay", response_model=WebhookDeliveryRead)
async def replay_dead_letter_webhook(
    delivery_id: uuid.UUID,
    workspace: Workspace = Depends(require_workspace),
    db: AsyncSession = Depends(get_session),
) -> WebhookDeliveryRead:
    result = await db.execute(
        select(WebhookDelivery).where(
            WebhookDelivery.id == delivery_id,
            WebhookDelivery.workspace_id == workspace.id,
        )
    )
    delivery = result.scalar_one_or_none()
    if delivery is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Webhook delivery not found"
        )

    if delivery.status != "dead_letter":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Webhook delivery with status {delivery.status!r} cannot be replayed",
        )

    # Reset attempt_count to 0: replay gives the full retry budget back.
    # Continuing from existing count would risk immediate re-dead-lettering on first attempt.
    delivery.status = "pending"
    delivery.attempt_count = 0
    delivery.next_attempt_at = datetime.now(timezone.utc)

    await write_audit_event(
        db,
        workspace_id=workspace.id,
        actor_type="api_key",
        actor_id=None,
        event_type="dead_letter_webhook_replayed",
        entity_type="webhook_delivery",
        entity_id=delivery.id,
    )
    await db.commit()
    await db.refresh(delivery)
    return WebhookDeliveryRead.model_validate(delivery)
