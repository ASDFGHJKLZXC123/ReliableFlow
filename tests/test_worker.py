"""Worker and transition tests -- no live DB."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from unittest.mock import patch

from app.models.job import JobStatus
from app.services.transitions import InvalidTransitionError, apply_transition
from app.services.worker import WorkerConfig, claim_next_job, process_job_once, recover_stuck_jobs
from app.workers.main import is_shutdown_requested, request_shutdown


@pytest.fixture(autouse=True)
def _patch_create_deliveries(request):
    """Patch create_deliveries_for_job so worker unit tests don't need real webhook DB setup."""
    with patch(
        "app.services.worker.create_deliveries_for_job",
        new_callable=AsyncMock,
        return_value=[],
    ):
        yield


NOW = datetime(2024, 6, 1, 10, 0, 0, tzinfo=timezone.utc)
WORKER_ID = "worker-test-1"


def _make_job(**overrides) -> SimpleNamespace:
    defaults = dict(
        id=uuid.uuid4(),
        workspace_id=uuid.uuid4(),
        job_type="email.mock_send",
        status=JobStatus.pending,
        attempt_count=0,
        max_attempts=5,
        payload={},
        locked_by=None,
        locked_until=None,
        last_error=None,
        run_after=NOW - timedelta(seconds=1),
        priority=0,
        created_at=NOW - timedelta(seconds=60),
    )
    defaults.update(overrides)
    return SimpleNamespace(**defaults)


def _make_db(scalar_result=None, scalars_result=None) -> AsyncMock:
    db = AsyncMock()
    result = MagicMock()
    result.scalar_one_or_none.return_value = scalar_result
    result.scalars.return_value.all.return_value = scalars_result or []
    db.execute.return_value = result
    db.add = MagicMock()
    db.flush = AsyncMock()
    db.commit = AsyncMock()
    return db


# ---------------------------------------------------------------------------
# Transition tests
# ---------------------------------------------------------------------------


class TestApplyTransition:
    def test_valid_pending_to_running(self):
        job = _make_job(status=JobStatus.pending)
        apply_transition(job, JobStatus.running)
        assert job.status == JobStatus.running

    def test_invalid_transition_raises(self):
        job = _make_job(status=JobStatus.succeeded)
        with pytest.raises(InvalidTransitionError):
            apply_transition(job, JobStatus.running)

    def test_dead_letter_can_transition_to_pending_for_replay(self):
        # Capstone 5: dead_letter -> pending is valid to support replay endpoint
        job = _make_job(status=JobStatus.dead_letter)
        apply_transition(job, JobStatus.pending)
        assert job.status == JobStatus.pending

    def test_dead_letter_cannot_transition_to_running(self):
        job = _make_job(status=JobStatus.dead_letter)
        with pytest.raises(InvalidTransitionError):
            apply_transition(job, JobStatus.running)

    def test_running_to_succeeded(self):
        job = _make_job(status=JobStatus.running)
        apply_transition(job, JobStatus.succeeded)
        assert job.status == JobStatus.succeeded

    def test_running_to_pending_recovery(self):
        job = _make_job(status=JobStatus.running)
        apply_transition(job, JobStatus.pending)
        assert job.status == JobStatus.pending


# ---------------------------------------------------------------------------
# claim_next_job tests
# ---------------------------------------------------------------------------


class TestClaimNextJob:
    async def test_returns_none_when_no_jobs(self):
        db = _make_db(scalar_result=None)
        config = WorkerConfig(worker_id=WORKER_ID, lock_seconds=300)
        result = await claim_next_job(db, config, NOW)
        assert result is None

    async def test_claims_pending_job(self):
        job = _make_job(status=JobStatus.pending, attempt_count=0)
        db = _make_db(scalar_result=job)
        config = WorkerConfig(worker_id=WORKER_ID, lock_seconds=300)

        returned = await claim_next_job(db, config, NOW)

        assert returned is job
        assert job.status == JobStatus.running
        assert job.attempt_count == 1
        assert job.locked_by == WORKER_ID
        assert job.locked_until == NOW + timedelta(seconds=300)
        db.flush.assert_awaited_once()

    async def test_lock_seconds_respected(self):
        job = _make_job(status=JobStatus.pending)
        db = _make_db(scalar_result=job)
        config = WorkerConfig(worker_id=WORKER_ID, lock_seconds=60)

        await claim_next_job(db, config, NOW)

        assert job.locked_until == NOW + timedelta(seconds=60)


# ---------------------------------------------------------------------------
# process_job_once: success path
# ---------------------------------------------------------------------------


class TestProcessJobOnceSuccess:
    async def test_succeeded_sets_status_and_clears_lock(self):
        job = _make_job(status=JobStatus.pending, attempt_count=0)
        db = _make_db(scalar_result=job)

        async def ok_handler(j):
            pass

        await process_job_once(
            db,
            WorkerConfig(worker_id=WORKER_ID),
            handlers={"email.mock_send": ok_handler},
            now_fn=lambda: NOW,
        )

        assert job.status == JobStatus.succeeded
        assert job.locked_by is None
        assert job.locked_until is None
        db.commit.assert_awaited_once()

    async def test_attempt_record_added(self):
        job = _make_job(status=JobStatus.pending, attempt_count=0)
        db = _make_db(scalar_result=job)

        async def ok_handler(j):
            pass

        await process_job_once(
            db,
            WorkerConfig(worker_id=WORKER_ID),
            handlers={"email.mock_send": ok_handler},
            now_fn=lambda: NOW,
        )

        db.add.assert_called_once()
        attempt = db.add.call_args[0][0]
        assert attempt.status == JobStatus.succeeded
        assert attempt.worker_id == WORKER_ID


# ---------------------------------------------------------------------------
# process_job_once: failure / retry path
# ---------------------------------------------------------------------------


class TestProcessJobOnceFailure:
    async def test_failed_with_retries_remaining_reschedules(self):
        job = _make_job(status=JobStatus.pending, attempt_count=0, max_attempts=5)
        db = _make_db(scalar_result=job)

        async def bad_handler(j):
            raise RuntimeError("boom")

        await process_job_once(
            db,
            WorkerConfig(worker_id=WORKER_ID),
            handlers={"email.mock_send": bad_handler},
            now_fn=lambda: NOW,
        )

        assert job.status == JobStatus.pending
        assert job.run_after > NOW
        assert job.last_error == "boom"
        attempt = db.add.call_args[0][0]
        assert attempt.status == JobStatus.failed

    async def test_failed_at_max_attempts_dead_letters(self):
        # attempt_count starts at 0; claim_next_job increments to 1; but for
        # dead-letter we need attempt_count == max_attempts after increment.
        # Simulate a job that has already used max_attempts-1 retries.
        job = _make_job(status=JobStatus.pending, attempt_count=4, max_attempts=5)
        db = _make_db(scalar_result=job)

        async def bad_handler(j):
            raise RuntimeError("final failure")

        await process_job_once(
            db,
            WorkerConfig(worker_id=WORKER_ID),
            handlers={"email.mock_send": bad_handler},
            now_fn=lambda: NOW,
        )

        assert job.status == JobStatus.dead_letter
        attempt = db.add.call_args[0][0]
        assert attempt.status == JobStatus.dead_letter

    async def test_no_handler_counts_as_failure(self):
        job = _make_job(
            status=JobStatus.pending, job_type="unknown.type", attempt_count=0, max_attempts=5
        )
        db = _make_db(scalar_result=job)

        await process_job_once(
            db,
            WorkerConfig(worker_id=WORKER_ID),
            handlers={},
            now_fn=lambda: NOW,
        )

        assert job.status == JobStatus.pending
        assert "unknown.type" in job.last_error


# ---------------------------------------------------------------------------
# recover_stuck_jobs
# ---------------------------------------------------------------------------


class TestRecoverStuckJobs:
    async def test_resets_stuck_running_jobs_to_pending(self):
        stuck1 = _make_job(
            status=JobStatus.running, locked_by=WORKER_ID, locked_until=NOW - timedelta(seconds=1)
        )
        stuck2 = _make_job(
            status=JobStatus.running, locked_by="other", locked_until=NOW - timedelta(seconds=60)
        )
        db = _make_db(scalars_result=[stuck1, stuck2])

        count = await recover_stuck_jobs(db, NOW)

        assert count == 2
        for job in (stuck1, stuck2):
            assert job.status == JobStatus.pending
            assert job.locked_by is None
            assert job.locked_until is None

        db.flush.assert_awaited_once()
        db.commit.assert_awaited_once()

    async def test_no_stuck_jobs_returns_zero(self):
        db = _make_db(scalars_result=[])

        count = await recover_stuck_jobs(db, NOW)

        assert count == 0

    async def test_expired_lock_recovery_resets_all_fields(self):
        """Jobs whose locked_until is in the past are reset to pending with lock cleared."""
        expired = _make_job(
            status=JobStatus.running,
            locked_by="worker-dead",
            locked_until=NOW - timedelta(seconds=600),
            attempt_count=2,
        )
        db = _make_db(scalars_result=[expired])

        count = await recover_stuck_jobs(db, NOW)

        assert count == 1
        assert expired.status == JobStatus.pending
        assert expired.locked_by is None
        assert expired.locked_until is None
        # attempt_count is preserved (not reset); retries continue from where left off
        assert expired.attempt_count == 2


# ---------------------------------------------------------------------------
# FOR UPDATE SKIP LOCKED proof
# ---------------------------------------------------------------------------


class TestClaimNextJobSkipLocked:
    async def test_query_uses_skip_locked(self):
        """claim_next_job must use WITH FOR UPDATE SKIP LOCKED so two concurrent
        workers can never receive the same job from the database layer."""
        captured_queries: list = []

        db = AsyncMock()
        result = MagicMock()
        result.scalar_one_or_none.return_value = None

        async def _capture(stmt):
            captured_queries.append(stmt)
            return result

        db.execute = _capture
        db.flush = AsyncMock()

        config = WorkerConfig(worker_id=WORKER_ID, lock_seconds=300)
        await claim_next_job(db, config, NOW)

        assert len(captured_queries) == 1
        from sqlalchemy.dialects import postgresql

        compiled = str(
            captured_queries[0].compile(
                dialect=postgresql.dialect(),
                compile_kwargs={"literal_binds": True},
            )
        )
        assert "FOR UPDATE" in compiled.upper()
        assert "SKIP LOCKED" in compiled.upper()

    async def test_claimed_job_not_returned_to_second_caller(self):
        """Once a job is claimed (status=running), a second call with a mock that
        returns None (simulating SKIP LOCKED exclusion) gets no job."""
        job = _make_job(status=JobStatus.pending, attempt_count=0)
        config = WorkerConfig(worker_id=WORKER_ID, lock_seconds=300)

        # First worker claims the job
        db1 = _make_db(scalar_result=job)
        first = await claim_next_job(db1, config, NOW)
        assert first is job
        assert job.status == JobStatus.running

        # Second worker path: DB returns None (SKIP LOCKED excluded the locked row)
        db2 = _make_db(scalar_result=None)
        second = await claim_next_job(db2, WorkerConfig(worker_id="worker-2"), NOW)
        assert second is None


# ---------------------------------------------------------------------------
# Structured log field tests
# ---------------------------------------------------------------------------


class TestStructuredLogFields:
    async def test_job_claimed_log_includes_required_fields(self, caplog):
        job = _make_job(status=JobStatus.pending, attempt_count=0)
        db = _make_db(scalar_result=job)

        async def ok_handler(j):
            pass

        import logging

        with caplog.at_level(logging.INFO, logger="app.services.worker"):
            await process_job_once(
                db,
                WorkerConfig(worker_id=WORKER_ID),
                handlers={"email.mock_send": ok_handler},
                now_fn=lambda: NOW,
            )

        claimed = next((r for r in caplog.records if r.getMessage() == "job_claimed"), None)
        assert claimed is not None
        assert hasattr(claimed, "worker_id")
        assert hasattr(claimed, "job_id")
        assert hasattr(claimed, "attempt_number")
        assert hasattr(claimed, "status")
        assert hasattr(claimed, "duration_ms")
        assert claimed.status == "running"

    async def test_job_succeeded_log_includes_required_fields(self, caplog):
        job = _make_job(status=JobStatus.pending, attempt_count=0)
        db = _make_db(scalar_result=job)

        async def ok_handler(j):
            pass

        import logging

        with caplog.at_level(logging.INFO, logger="app.services.worker"):
            await process_job_once(
                db,
                WorkerConfig(worker_id=WORKER_ID),
                handlers={"email.mock_send": ok_handler},
                now_fn=lambda: NOW,
            )

        succeeded = next((r for r in caplog.records if r.getMessage() == "job_succeeded"), None)
        assert succeeded is not None
        assert succeeded.status == "succeeded"
        assert isinstance(succeeded.duration_ms, int)

    async def test_job_claimed_log_job_id_matches_job(self, caplog):
        job = _make_job(status=JobStatus.pending, attempt_count=0)
        db = _make_db(scalar_result=job)

        async def ok_handler(j):
            pass

        import logging

        with caplog.at_level(logging.INFO, logger="app.services.worker"):
            await process_job_once(
                db,
                WorkerConfig(worker_id=WORKER_ID),
                handlers={"email.mock_send": ok_handler},
                now_fn=lambda: NOW,
            )

        claimed = next((r for r in caplog.records if r.getMessage() == "job_claimed"), None)
        assert claimed is not None
        assert claimed.job_id == str(job.id)

    async def test_job_recovered_log_includes_required_fields(self, caplog):
        stuck = _make_job(
            status=JobStatus.running,
            locked_by=WORKER_ID,
            locked_until=NOW - timedelta(seconds=1),
            attempt_count=2,
        )
        db = _make_db(scalars_result=[stuck])

        import logging

        with caplog.at_level(logging.WARNING, logger="app.services.worker"):
            await recover_stuck_jobs(db, NOW)

        recovered = next((r for r in caplog.records if r.getMessage() == "job_recovered"), None)
        assert recovered is not None
        assert recovered.worker_id == "recovery"
        assert recovered.attempt_number == 2
        assert recovered.status == "pending"
        assert recovered.duration_ms == 0


# ---------------------------------------------------------------------------
# Shutdown flag tests
# ---------------------------------------------------------------------------


class TestShutdownFlag:
    def test_is_shutdown_requested_returns_bool(self):
        result = is_shutdown_requested()
        assert isinstance(result, bool)

    def test_request_shutdown_sets_flag(self):
        import app.workers.main as worker_main

        original = worker_main._shutdown
        try:
            worker_main._shutdown = False
            request_shutdown(15, None)
            assert worker_main._shutdown is True
        finally:
            worker_main._shutdown = original
