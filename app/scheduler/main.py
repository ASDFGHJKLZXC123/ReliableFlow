"""Async scheduler entrypoint. Run with: python -m app.scheduler.main"""

from __future__ import annotations

import asyncio
import logging
import signal
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import configure_logging, log_event
from app.db.session import AsyncSessionLocal
from app.models.job import Job
from app.models.schedule import ScheduledJob
from app.services.audit_service import write_audit_event
from app.services.schedule_service import compute_next_run

POLL_INTERVAL_SECONDS = 10

logger = logging.getLogger(__name__)

_shutdown = False


def request_shutdown(signum: int, frame: object) -> None:
    global _shutdown
    _shutdown = True
    log_event(logger, "scheduler_shutdown_requested", signal=signum)


def is_shutdown_requested() -> bool:
    return _shutdown


async def process_one_schedule(db: AsyncSession, schedule: object) -> bool:
    """Create a job for one due schedule.

    Returns True if a new job was created, False if duplicate (already exists).
    Idempotency key = schedule_id + ':' + scheduled_run_time ISO string.
    next_run_at is computed from scheduled_run_time (not now()) to prevent drift.
    """
    scheduled_run_time: datetime = schedule.next_run_at
    idempotency_key = f"{schedule.id}:{scheduled_run_time.isoformat()}"
    new_next_run = compute_next_run(schedule.cron_expression, scheduled_run_time)

    # Pre-check: job already created for this slot (handles scheduler restart)
    existing_result = await db.execute(
        select(Job).where(
            Job.workspace_id == schedule.workspace_id,
            Job.idempotency_key == idempotency_key,
        )
    )
    if existing_result.scalar_one_or_none() is not None:
        schedule.last_run_at = scheduled_run_time
        schedule.next_run_at = new_next_run
        await db.commit()
        log_event(
            logger,
            "scheduler_slot_already_exists",
            schedule_id=str(schedule.id),
            idempotency_key=idempotency_key,
        )
        return False

    job = Job(
        workspace_id=schedule.workspace_id,
        job_type=schedule.job_type,
        payload=schedule.payload_template_json,
        idempotency_key=idempotency_key,
    )
    db.add(job)

    await write_audit_event(
        db,
        workspace_id=schedule.workspace_id,
        actor_type="system",
        actor_id=None,
        event_type="scheduled_job_created",
        entity_type="schedule",
        entity_id=schedule.id,
        metadata={"idempotency_key": idempotency_key},
    )

    schedule.last_run_at = scheduled_run_time
    schedule.next_run_at = new_next_run

    try:
        await db.commit()
        log_event(
            logger,
            "scheduler_job_created",
            schedule_id=str(schedule.id),
            idempotency_key=idempotency_key,
        )
        return True
    except IntegrityError:
        await db.rollback()
        log_event(
            logger,
            "scheduler_integrity_error_duplicate",
            level=logging.WARNING,
            schedule_id=str(schedule.id),
            idempotency_key=idempotency_key,
        )
        return False


async def process_due_schedules(db: AsyncSession) -> int:
    """Poll and process all due active schedules. Returns count of jobs created."""
    now = datetime.now(timezone.utc)
    result = await db.execute(
        select(ScheduledJob).where(
            ScheduledJob.is_active == True,  # noqa: E712
            ScheduledJob.next_run_at <= now,
        )
    )
    schedules = list(result.scalars().all())
    created = 0
    for schedule in schedules:
        if await process_one_schedule(db, schedule):
            created += 1
    return created


async def run_scheduler() -> None:
    global _shutdown
    _shutdown = False

    signal.signal(signal.SIGTERM, request_shutdown)
    signal.signal(signal.SIGINT, request_shutdown)

    log_event(logger, "scheduler_started")

    while not _shutdown:
        try:
            async with AsyncSessionLocal() as db:
                await process_due_schedules(db)
        except Exception as exc:
            log_event(logger, "scheduler_poll_error", level=logging.ERROR, error=str(exc))
        if not _shutdown:
            await asyncio.sleep(POLL_INTERVAL_SECONDS)

    log_event(logger, "scheduler_stopped")


if __name__ == "__main__":
    configure_logging()
    asyncio.run(run_scheduler())
