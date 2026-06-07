from app.models.job import JobStatus

VALID_TRANSITIONS: dict[JobStatus, set[JobStatus]] = {
    JobStatus.pending: {JobStatus.running, JobStatus.canceled},
    JobStatus.running: {
        JobStatus.succeeded,
        JobStatus.failed,
        JobStatus.canceled,
        JobStatus.pending,
    },
    JobStatus.failed: {JobStatus.dead_letter, JobStatus.pending},
    JobStatus.succeeded: set(),
    JobStatus.dead_letter: {JobStatus.pending},
    JobStatus.canceled: set(),
}


class InvalidTransitionError(Exception):
    pass


def is_valid_transition(from_status: JobStatus, to_status: JobStatus) -> bool:
    return to_status in VALID_TRANSITIONS.get(from_status, set())


def apply_transition(job: object, new_status: JobStatus) -> None:
    """Set job.status to new_status after validating the transition."""
    if not is_valid_transition(job.status, new_status):
        raise InvalidTransitionError(f"Invalid transition: {job.status} -> {new_status}")
    job.status = new_status
