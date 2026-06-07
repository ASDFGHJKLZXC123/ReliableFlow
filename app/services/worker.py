from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Awaitable, Callable

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.job import Job, JobAttempt, JobStatus
from app.services.retry import calculate_next_run_after, should_dead_letter
from app.services.transitions import apply_transition
from app.services.webhook_delivery_service import create_deliveries_for_job

Handler = Callable[[Job], Awaitable[None]]

logger = logging.getLogger(__name__)


@dataclass
class WorkerConfig:
    worker_id: str
    lock_seconds: int = 300
    jitter_seconds: int = 0


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


async def _handle_email_mock_send(job: Job) -> None:
    # stub - real email dispatch is deferred to a future capstone
    pass


async def _handle_report_generate(job: Job) -> None:
    # stub - real report dispatch is deferred to a future capstone
    pass


DEFAULT_HANDLERS: dict[str, Handler] = {
    "email.mock_send": _handle_email_mock_send,
    "report.generate": _handle_report_generate,
}


async def claim_next_job(
    db: AsyncSession, config: WorkerConfig, now: datetime
) -> Job | None:
    result = await db.execute(
        sa.select(Job)
        .where(Job.status == JobStatus.pending)
        .where(Job.run_after <= now)
        .order_by(Job.priority.desc(), Job.created_at.asc())
        .limit(1)
        .with_for_update(skip_locked=True)
    )
    job = result.scalar_one_or_none()
    if job is None:
        return None

    apply_transition(job, JobStatus.running)
    job.attempt_count += 1
    job.locked_by = config.worker_id
    job.locked_until = now + timedelta(seconds=config.lock_seconds)
    await db.flush()
    return job


async def process_job_once(
    db: AsyncSession,
    config: WorkerConfig,
    handlers: dict[str, Handler] | None = None,
    now_fn: Callable[[], datetime] | None = None,
) -> Job | None:
    if handlers is None:
        handlers = DEFAULT_HANDLERS
    if now_fn is None:
        now_fn = _utc_now

    now = now_fn()
    job = await claim_next_job(db, config, now)
    if job is None:
        return None

    logger.info(
        "job_claimed",
        extra={
            "worker_id": config.worker_id,
            "job_id": str(job.id),
            "attempt_number": job.attempt_count,
            "job_type": job.job_type,
            "status": "running",
            "duration_ms": 0,
        },
    )

    attempt = JobAttempt(
        job_id=job.id,
        worker_id=config.worker_id,
        attempt_number=job.attempt_count,
        status=JobStatus.running,
        started_at=now,
    )
    db.add(attempt)
    await db.flush()

    handler = handlers.get(job.job_type)
    finished_at = now_fn()
    duration_ms = int((finished_at - now).total_seconds() * 1000)
    try:
        if handler is None:
            raise ValueError(f"No handler for job_type={job.job_type!r}")
        await handler(job)
        finished_at = now_fn()
        duration_ms = int((finished_at - now).total_seconds() * 1000)
        apply_transition(job, JobStatus.succeeded)
        attempt.status = JobStatus.succeeded
        delivery_payload = {
            "job_id": str(job.id),
            "workspace_id": str(job.workspace_id),
            "job_type": job.job_type,
            "status": "succeeded",
            "payload": job.payload,
        }
        await create_deliveries_for_job(
            str(job.id), str(job.workspace_id), "job.succeeded", delivery_payload, db
        )
        logger.info(
            "job_succeeded",
            extra={
                "worker_id": config.worker_id,
                "job_id": str(job.id),
                "attempt_number": job.attempt_count,
                "status": "succeeded",
                "duration_ms": duration_ms,
            },
        )
    except Exception as exc:
        finished_at = now_fn()
        duration_ms = int((finished_at - now).total_seconds() * 1000)
        apply_transition(job, JobStatus.failed)
        job.last_error = str(exc)
        if should_dead_letter(job.attempt_count, job.max_attempts):
            apply_transition(job, JobStatus.dead_letter)
            attempt.status = JobStatus.dead_letter
            logger.warning(
                "job_dead_lettered",
                extra={
                    "worker_id": config.worker_id,
                    "job_id": str(job.id),
                    "attempt_number": job.attempt_count,
                    "status": "dead_letter",
                    "duration_ms": duration_ms,
                    "error": str(exc),
                },
            )
        else:
            apply_transition(job, JobStatus.pending)
            job.run_after = calculate_next_run_after(
                job.attempt_count, finished_at, config.jitter_seconds
            )
            attempt.status = JobStatus.failed
            logger.warning(
                "job_failed_retrying",
                extra={
                    "worker_id": config.worker_id,
                    "job_id": str(job.id),
                    "attempt_number": job.attempt_count,
                    "status": "failed",
                    "duration_ms": duration_ms,
                    "error": str(exc),
                },
            )

    attempt.finished_at = finished_at
    job.locked_by = None
    job.locked_until = None
    await db.commit()
    return job


async def recover_stuck_jobs(
    db: AsyncSession, now: datetime, limit: int = 100
) -> int:
    result = await db.execute(
        sa.select(Job)
        .where(Job.status == JobStatus.running)
        .where(Job.locked_until < now)
        .limit(limit)
        .with_for_update(skip_locked=True)
    )
    jobs = result.scalars().all()
    for job in jobs:
        # Intentional: recovery is a liveness reset, not a new attempt.
        # attempt_count is not incremented; a stuck job does not consume retry budget.
        apply_transition(job, JobStatus.pending)
        job.locked_by = None
        job.locked_until = None
        logger.warning(
            "job_recovered",
            extra={
                "worker_id": "recovery",
                "job_id": str(job.id),
                "attempt_number": job.attempt_count,
                "status": "pending",
                "duration_ms": 0,
            },
        )
    await db.flush()
    await db.commit()
    return len(jobs)
