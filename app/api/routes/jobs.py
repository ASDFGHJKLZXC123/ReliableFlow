import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_workspace
from app.db.session import get_session
from app.models.job import Job, JobStatus
from app.models.workspace import Workspace
from app.schemas.job import JobCreate, JobListRead, JobRead

router = APIRouter(prefix="/api/v1/jobs", tags=["jobs"])


@router.post("", response_model=JobRead, status_code=status.HTTP_201_CREATED)
async def create_job(
    body: JobCreate,
    response: Response,
    workspace: Workspace = Depends(require_workspace),
    db: AsyncSession = Depends(get_session),
) -> JobRead:
    if body.idempotency_key is not None:
        existing = await db.execute(
            select(Job).where(
                Job.workspace_id == workspace.id,
                Job.idempotency_key == body.idempotency_key,
            )
        )
        existing_job = existing.scalar_one_or_none()
        if existing_job is not None:
            response.status_code = status.HTTP_200_OK
            return JobRead.model_validate(existing_job)

    job = Job(
        workspace_id=workspace.id,
        job_type=body.job_type,
        payload=body.payload,
        idempotency_key=body.idempotency_key,
        **({"run_after": body.run_after} if body.run_after is not None else {}),
    )
    db.add(job)
    try:
        await db.commit()
    except IntegrityError:
        # Concurrent duplicate request likely hit the partial unique index before us.
        # Recovery is gated solely on idempotency_key presence: if no key was supplied,
        # there is nothing to re-fetch, so re-raise immediately. If a key is present,
        # rollback and attempt a tenant-scoped re-fetch regardless of the specific
        # IntegrityError subtype. SQLSTATE / UniqueViolation is not inspected.
        if body.idempotency_key is None:
            raise
        await db.rollback()
        result = await db.execute(
            select(Job).where(
                Job.workspace_id == workspace.id,
                Job.idempotency_key == body.idempotency_key,
            )
        )
        existing_job = result.scalar_one_or_none()
        if existing_job is None:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Idempotency conflict but existing job not found",
            )
        response.status_code = status.HTTP_200_OK
        return JobRead.model_validate(existing_job)
    await db.refresh(job)
    return JobRead.model_validate(job)


@router.get("", response_model=JobListRead)
async def list_jobs(
    workspace: Workspace = Depends(require_workspace),
    db: AsyncSession = Depends(get_session),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    status: JobStatus | None = Query(default=None),
) -> JobListRead:
    filters = [Job.workspace_id == workspace.id]
    if status is not None:
        filters.append(Job.status == status)

    total_result = await db.execute(
        select(func.count()).select_from(Job).where(*filters)
    )
    total = total_result.scalar_one()

    jobs_result = await db.execute(
        select(Job)
        .where(*filters)
        .order_by(Job.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    jobs = list(jobs_result.scalars().all())
    return JobListRead(items=[JobRead.model_validate(j) for j in jobs], total=total)


@router.get("/{job_id}", response_model=JobRead)
async def get_job(
    job_id: uuid.UUID,
    workspace: Workspace = Depends(require_workspace),
    db: AsyncSession = Depends(get_session),
) -> JobRead:
    result = await db.execute(
        select(Job).where(Job.id == job_id, Job.workspace_id == workspace.id)
    )
    job = result.scalar_one_or_none()
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    return JobRead.model_validate(job)
