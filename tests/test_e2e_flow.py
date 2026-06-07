"""End-to-end in-process flow test: job enqueue -> worker claim -> webhook delivery enqueue.

Uses mocked DB -- no live server or database required.
Proves the integration between job processing (worker) and webhook delivery creation.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

from app.models.job import JobStatus
from app.services.worker import WorkerConfig, process_job_once

NOW = datetime(2024, 6, 1, 10, 0, 0, tzinfo=timezone.utc)


def _make_job(**overrides):
    from types import SimpleNamespace

    defaults = dict(
        id=uuid.uuid4(),
        workspace_id=uuid.uuid4(),
        job_type="email.mock_send",
        status=JobStatus.pending,
        attempt_count=0,
        max_attempts=5,
        payload={"to": "user@example.com"},
        locked_by=None,
        locked_until=None,
        last_error=None,
        run_after=NOW - timedelta(seconds=1),
        priority=0,
        created_at=NOW - timedelta(seconds=60),
    )
    defaults.update(overrides)
    return SimpleNamespace(**defaults)


async def test_full_e2e_job_to_webhook_flow():
    """
    Proves the worker->create_deliveries_for_job integration end-to-end (in-process, mocked DB):
      1. A pending job is claimed and processed to succeeded.
      2. create_deliveries_for_job is called with the correct job_id, workspace_id, and event_type.

    Note: process_job_once calls create_deliveries_for_job to enqueue pending webhook deliveries.
    Dispatching (deliver_webhook) is a separate async step outside the worker loop; that path
    is covered by the webhook delivery service tests.
    """
    job = _make_job()
    job_id = job.id
    ws_id = job.workspace_id

    db = AsyncMock()
    claim_result = MagicMock()
    claim_result.scalar_one_or_none.return_value = job
    db.execute = AsyncMock(return_value=claim_result)
    db.add = MagicMock()
    db.flush = AsyncMock()
    db.commit = AsyncMock()

    deliveries_created: list = []

    async def _fake_create(job_id_str, ws_id_str, event_type, payload, _db):
        deliveries_created.append((job_id_str, ws_id_str, event_type))
        return []

    with patch("app.services.worker.create_deliveries_for_job", side_effect=_fake_create):
        result = await process_job_once(
            db,
            WorkerConfig(worker_id="e2e-worker"),
            handlers={"email.mock_send": AsyncMock()},
            now_fn=lambda: NOW,
        )

    assert result is job
    assert job.status == JobStatus.succeeded
    assert job.locked_by is None

    assert len(deliveries_created) == 1
    jid, wsid, evt = deliveries_created[0]
    assert jid == str(job_id)
    assert wsid == str(ws_id)
    assert evt == "job.succeeded"


async def test_full_e2e_job_failure_no_webhook_delivery():
    """
    A job that fails on first attempt does NOT trigger webhook delivery
    (it stays pending for retry, not succeeded).
    """
    job = _make_job(attempt_count=0, max_attempts=5)

    db = AsyncMock()
    claim_result = MagicMock()
    claim_result.scalar_one_or_none.return_value = job
    db.execute = AsyncMock(return_value=claim_result)
    db.add = MagicMock()
    db.flush = AsyncMock()
    db.commit = AsyncMock()

    deliveries_created: list = []

    async def _fake_create(job_id_str, ws_id_str, event_type, payload, _db):
        deliveries_created.append(event_type)
        return []

    async def _bad_handler(j):
        raise RuntimeError("transient failure")

    with patch("app.services.worker.create_deliveries_for_job", side_effect=_fake_create):
        await process_job_once(
            db,
            WorkerConfig(worker_id="e2e-worker"),
            handlers={"email.mock_send": _bad_handler},
            now_fn=lambda: NOW,
        )

    assert job.status == JobStatus.pending
    # No succeeded delivery created on failure
    assert "job.succeeded" not in deliveries_created
