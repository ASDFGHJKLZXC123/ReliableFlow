"""Workspace-scoped metrics summary endpoint."""

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_workspace
from app.db.session import get_session
from app.models.job import Job, JobStatus
from app.models.schedule import ScheduledJob
from app.models.webhook import WebhookDelivery
from app.models.workspace import Workspace

router = APIRouter(prefix="/api/v1/metrics", tags=["metrics"])


def _status_str(value: object) -> str:
    return str(value.value) if hasattr(value, "value") else str(value)  # type: ignore[union-attr]


@router.get("/summary")
async def get_metrics_summary(
    workspace: Workspace = Depends(require_workspace),
    db: AsyncSession = Depends(get_session),
) -> dict:
    ws_id = workspace.id

    # jobs by status
    job_rows = await db.execute(
        select(Job.status, func.count(Job.id)).where(Job.workspace_id == ws_id).group_by(Job.status)
    )
    jobs_by_status: dict[str, int] = {_status_str(row[0]): row[1] for row in job_rows}

    # webhook deliveries by status
    wh_rows = await db.execute(
        select(WebhookDelivery.status, func.count(WebhookDelivery.id))
        .where(WebhookDelivery.workspace_id == ws_id)
        .group_by(WebhookDelivery.status)
    )
    webhook_deliveries_by_status: dict[str, int] = {_status_str(row[0]): row[1] for row in wh_rows}

    # schedules active / inactive
    sched_rows = await db.execute(
        select(ScheduledJob.is_active, func.count(ScheduledJob.id))
        .where(ScheduledJob.workspace_id == ws_id)
        .group_by(ScheduledJob.is_active)
    )
    schedules_by_status = {"active": 0, "inactive": 0}
    for is_active, count in sched_rows:
        key = "active" if is_active else "inactive"
        schedules_by_status[key] = count

    dead_letter_jobs = jobs_by_status.get(JobStatus.dead_letter.value, 0)
    dead_letter_webhooks = webhook_deliveries_by_status.get("dead_letter", 0)

    total_jobs = sum(jobs_by_status.values())
    total_webhooks = sum(webhook_deliveries_by_status.values())
    total_schedules = sum(schedules_by_status.values())

    return {
        "workspace_id": str(ws_id),
        "jobs_by_status": jobs_by_status,
        "webhook_deliveries_by_status": webhook_deliveries_by_status,
        "schedules_by_status": schedules_by_status,
        "dead_letter_jobs": dead_letter_jobs,
        "dead_letter_webhooks": dead_letter_webhooks,
        "totals": {
            "jobs": total_jobs,
            "webhook_deliveries": total_webhooks,
            "schedules": total_schedules,
        },
    }
