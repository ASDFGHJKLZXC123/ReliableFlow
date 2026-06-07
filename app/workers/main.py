"""Async worker entrypoint. Run with: python -m app.workers.main"""

from __future__ import annotations

import asyncio
import logging
import signal
import uuid

from app.core.logging import configure_logging, log_event
from app.db.session import AsyncSessionLocal
from app.services.worker import WorkerConfig, process_job_once

POLL_INTERVAL_SECONDS = 5

logger = logging.getLogger(__name__)

_shutdown = False


def request_shutdown(signum: int, frame: object) -> None:
    global _shutdown
    _shutdown = True
    log_event(logger, "shutdown_requested", signal=signum)


def is_shutdown_requested() -> bool:
    return _shutdown


async def run_worker() -> None:
    global _shutdown
    _shutdown = False

    signal.signal(signal.SIGTERM, request_shutdown)
    signal.signal(signal.SIGINT, request_shutdown)

    worker_id = str(uuid.uuid4())
    config = WorkerConfig(worker_id=worker_id)
    log_event(logger, "worker_started", worker_id=worker_id)

    while not _shutdown:
        async with AsyncSessionLocal() as db:
            job = await process_job_once(db, config)
        if job is None and not _shutdown:
            await asyncio.sleep(POLL_INTERVAL_SECONDS)

    log_event(logger, "worker_stopped", worker_id=worker_id)


if __name__ == "__main__":
    configure_logging()
    asyncio.run(run_worker())
