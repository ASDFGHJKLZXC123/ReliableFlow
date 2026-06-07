import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_workspace
from app.db.session import get_session
from app.models.schedule import ScheduledJob
from app.models.workspace import Workspace
from app.schemas.schedule import ScheduleCreate, ScheduleListRead, ScheduleRead, ScheduleUpdate
from app.services.schedule_service import compute_next_run

from datetime import timezone, datetime

router = APIRouter(prefix="/api/v1/schedules", tags=["schedules"])


@router.post("", response_model=ScheduleRead, status_code=status.HTTP_201_CREATED)
async def create_schedule(
    body: ScheduleCreate,
    workspace: Workspace = Depends(require_workspace),
    db: AsyncSession = Depends(get_session),
) -> ScheduleRead:
    now = datetime.now(timezone.utc)
    next_run = compute_next_run(body.cron_expression, now)
    schedule = ScheduledJob(
        workspace_id=workspace.id,
        name=body.name,
        job_type=body.job_type,
        cron_expression=body.cron_expression,
        payload_template_json=body.payload_template_json,
        is_active=body.is_active,
        next_run_at=next_run,
    )
    db.add(schedule)
    await db.commit()
    await db.refresh(schedule)
    return ScheduleRead.model_validate(schedule)


@router.get("", response_model=ScheduleListRead)
async def list_schedules(
    workspace: Workspace = Depends(require_workspace),
    db: AsyncSession = Depends(get_session),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> ScheduleListRead:
    count_result = await db.execute(
        select(func.count()).select_from(ScheduledJob).where(
            ScheduledJob.workspace_id == workspace.id
        )
    )
    total = count_result.scalar_one()

    schedules_result = await db.execute(
        select(ScheduledJob)
        .where(ScheduledJob.workspace_id == workspace.id)
        .order_by(ScheduledJob.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    schedules = list(schedules_result.scalars().all())
    return ScheduleListRead(items=[ScheduleRead.model_validate(s) for s in schedules], total=total)


@router.get("/{schedule_id}", response_model=ScheduleRead)
async def get_schedule(
    schedule_id: uuid.UUID,
    workspace: Workspace = Depends(require_workspace),
    db: AsyncSession = Depends(get_session),
) -> ScheduleRead:
    result = await db.execute(
        select(ScheduledJob).where(
            ScheduledJob.id == schedule_id,
            ScheduledJob.workspace_id == workspace.id,
        )
    )
    schedule = result.scalar_one_or_none()
    if schedule is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Schedule not found")
    return ScheduleRead.model_validate(schedule)


@router.patch("/{schedule_id}", response_model=ScheduleRead)
async def update_schedule(
    schedule_id: uuid.UUID,
    body: ScheduleUpdate,
    workspace: Workspace = Depends(require_workspace),
    db: AsyncSession = Depends(get_session),
) -> ScheduleRead:
    result = await db.execute(
        select(ScheduledJob).where(
            ScheduledJob.id == schedule_id,
            ScheduledJob.workspace_id == workspace.id,
        )
    )
    schedule = result.scalar_one_or_none()
    if schedule is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Schedule not found")

    if body.name is not None:
        schedule.name = body.name
    if body.payload_template_json is not None:
        schedule.payload_template_json = body.payload_template_json
    if body.is_active is not None:
        schedule.is_active = body.is_active
    if body.cron_expression is not None:
        schedule.cron_expression = body.cron_expression
        schedule.next_run_at = compute_next_run(body.cron_expression, datetime.now(timezone.utc))

    await db.commit()
    await db.refresh(schedule)
    return ScheduleRead.model_validate(schedule)


@router.delete("/{schedule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_schedule(
    schedule_id: uuid.UUID,
    workspace: Workspace = Depends(require_workspace),
    db: AsyncSession = Depends(get_session),
) -> None:
    result = await db.execute(
        select(ScheduledJob).where(
            ScheduledJob.id == schedule_id,
            ScheduledJob.workspace_id == workspace.id,
        )
    )
    schedule = result.scalar_one_or_none()
    if schedule is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Schedule not found")
    await db.delete(schedule)
    await db.commit()
