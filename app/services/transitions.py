from app.models.job import JobStatus

VALID_TRANSITIONS: dict[JobStatus, set[JobStatus]] = {
    JobStatus.pending: {JobStatus.running, JobStatus.canceled},
    JobStatus.running: {JobStatus.succeeded, JobStatus.failed, JobStatus.canceled},
    JobStatus.failed: {JobStatus.dead_letter, JobStatus.pending},
    JobStatus.succeeded: set(),
    JobStatus.dead_letter: set(),
    JobStatus.canceled: set(),
}


def is_valid_transition(from_status: JobStatus, to_status: JobStatus) -> bool:
    return to_status in VALID_TRANSITIONS.get(from_status, set())
