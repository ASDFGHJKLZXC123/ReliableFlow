"""Tests for scheduler service logic -- no live DB."""

import uuid
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

from app.models.audit import AuditEvent
from app.models.job import Job
from app.scheduler.main import process_one_schedule
from app.services.schedule_service import compute_next_run


def _schedule(
    *,
    cron: str = "0 9 * * *",
    next_run_at: datetime | None = None,
) -> SimpleNamespace:
    if next_run_at is None:
        next_run_at = datetime(2026, 6, 7, 9, 0, 0, tzinfo=timezone.utc)
    return SimpleNamespace(
        id=uuid.uuid4(),
        workspace_id=uuid.uuid4(),
        job_type="report.generate",
        cron_expression=cron,
        payload_template_json={"report": "daily"},
        next_run_at=next_run_at,
        last_run_at=None,
    )


def _mock_db(*, existing_job=None) -> AsyncMock:
    """Return a mock AsyncSession with configurable execute response."""
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = existing_job

    db = AsyncMock()
    db.add = MagicMock()
    db.commit = AsyncMock()
    db.rollback = AsyncMock()
    db.execute = AsyncMock(return_value=mock_result)
    return db


# ---------------------------------------------------------------------------
# compute_next_run
# ---------------------------------------------------------------------------


class TestComputeNextRun:
    def test_daily_9am_advances_one_day(self):
        base = datetime(2026, 6, 7, 9, 0, 0, tzinfo=timezone.utc)
        result = compute_next_run("0 9 * * *", base)
        assert result == datetime(2026, 6, 8, 9, 0, 0, tzinfo=timezone.utc)

    def test_result_is_timezone_aware(self):
        base = datetime(2026, 6, 7, 9, 0, 0, tzinfo=timezone.utc)
        result = compute_next_run("0 9 * * *", base)
        assert result.tzinfo is not None

    def test_every_minute_advances_one_minute(self):
        base = datetime(2026, 6, 7, 12, 0, 0, tzinfo=timezone.utc)
        result = compute_next_run("* * * * *", base)
        assert result == datetime(2026, 6, 7, 12, 1, 0, tzinfo=timezone.utc)

    def test_same_base_always_gives_same_result(self):
        base = datetime(2026, 6, 7, 9, 0, 0, tzinfo=timezone.utc)
        r1 = compute_next_run("0 9 * * *", base)
        r2 = compute_next_run("0 9 * * *", base)
        assert r1 == r2


# ---------------------------------------------------------------------------
# process_one_schedule
# ---------------------------------------------------------------------------


class TestProcessOneSchedule:
    async def test_creates_job_for_due_schedule(self):
        sched = _schedule()
        db = _mock_db(existing_job=None)

        result = await process_one_schedule(db, sched)

        assert result is True
        # db.add called twice: Job + AuditEvent
        assert db.add.call_count == 2
        db.commit.assert_called_once()

    async def test_job_has_correct_idempotency_key(self):
        sched = _schedule()
        original_next_run = sched.next_run_at  # capture before function updates it
        added_objects: list = []
        db = _mock_db(existing_job=None)
        db.add = MagicMock(side_effect=added_objects.append)

        await process_one_schedule(db, sched)

        job_obj = next(o for o in added_objects if isinstance(o, Job))
        expected_key = f"{sched.id}:{original_next_run.isoformat()}"
        assert job_obj.idempotency_key == expected_key

    async def test_audit_event_written_with_system_actor(self):
        sched = _schedule()
        added_objects: list = []
        db = _mock_db(existing_job=None)
        db.add = MagicMock(side_effect=added_objects.append)

        await process_one_schedule(db, sched)

        audit = next(o for o in added_objects if isinstance(o, AuditEvent))
        assert audit.actor_type == "system"
        assert audit.actor_id is None
        assert audit.event_type == "scheduled_job_created"
        assert audit.entity_type == "schedule"
        assert audit.entity_id == sched.id

    async def test_next_run_at_advances_from_scheduled_time_not_now(self):
        """Invariant: next_run_at computed from scheduled_run_time, not from now(),
        so calling compute_next_run twice from the same base always gives the same result."""
        scheduled_time = datetime(2026, 6, 7, 9, 0, 0, tzinfo=timezone.utc)
        sched = _schedule(cron="0 9 * * *", next_run_at=scheduled_time)
        db = _mock_db(existing_job=None)

        await process_one_schedule(db, sched)

        expected_next = datetime(2026, 6, 8, 9, 0, 0, tzinfo=timezone.utc)
        assert sched.next_run_at == expected_next

    async def test_last_run_at_set_to_scheduled_time(self):
        scheduled_time = datetime(2026, 6, 7, 9, 0, 0, tzinfo=timezone.utc)
        sched = _schedule(next_run_at=scheduled_time)
        db = _mock_db(existing_job=None)

        await process_one_schedule(db, sched)

        assert sched.last_run_at == scheduled_time

    async def test_duplicate_pre_check_skips_job_creation(self):
        """When a job with the same idempotency_key already exists, no new Job is added."""
        sched = _schedule()
        existing_job = MagicMock(spec=Job)
        db = _mock_db(existing_job=existing_job)
        added_objects: list = []
        db.add = MagicMock(side_effect=added_objects.append)

        result = await process_one_schedule(db, sched)

        assert result is False
        assert not any(isinstance(o, Job) for o in added_objects)
        # Schedule should still be advanced
        assert sched.next_run_at != datetime(2026, 6, 7, 9, 0, 0, tzinfo=timezone.utc)
        db.commit.assert_called_once()

    async def test_integrity_error_returns_false_without_exception(self):
        """IntegrityError on commit (concurrent race) returns False gracefully."""
        from sqlalchemy.exc import IntegrityError as SAIntegrityError

        sched = _schedule()
        db = _mock_db(existing_job=None)
        db.commit = AsyncMock(side_effect=SAIntegrityError("unique", {}, Exception()))

        result = await process_one_schedule(db, sched)

        assert result is False
        db.rollback.assert_called_once()

    async def test_scheduler_job_created_log_includes_schedule_id_and_idempotency_key(self, caplog):
        import logging

        sched = _schedule()
        db = _mock_db(existing_job=None)

        with caplog.at_level(logging.INFO, logger="app.scheduler.main"):
            await process_one_schedule(db, sched)

        record = next(
            (r for r in caplog.records if r.getMessage() == "scheduler_job_created"), None
        )
        assert record is not None
        assert record.schedule_id == str(sched.id)
        expected_key = (
            f"{sched.id}:{datetime(2026, 6, 7, 9, 0, 0, tzinfo=timezone.utc).isoformat()}"
        )
        assert record.idempotency_key == expected_key

    async def test_scheduler_duplicate_log_includes_schedule_id_and_idempotency_key(self, caplog):
        import logging
        from unittest.mock import MagicMock
        from app.models.job import Job

        sched = _schedule()
        existing_job = MagicMock(spec=Job)
        db = _mock_db(existing_job=existing_job)

        with caplog.at_level(logging.INFO, logger="app.scheduler.main"):
            await process_one_schedule(db, sched)

        record = next(
            (r for r in caplog.records if r.getMessage() == "scheduler_slot_already_exists"), None
        )
        assert record is not None
        assert record.schedule_id == str(sched.id)
        assert hasattr(record, "idempotency_key")

    async def test_no_drift_invariant(self):
        """Calling process_one_schedule repeatedly with the same base gives consistent next_run_at."""
        scheduled_time = datetime(2026, 6, 7, 9, 0, 0, tzinfo=timezone.utc)
        cron = "0 9 * * *"

        # Simulate two scheduler ticks both processing the same scheduled_time
        expected_next = compute_next_run(cron, scheduled_time)

        for _ in range(3):
            sched = _schedule(cron=cron, next_run_at=scheduled_time)
            db = _mock_db(existing_job=None)
            await process_one_schedule(db, sched)
            assert sched.next_run_at == expected_next, "next_run_at must be deterministic"
