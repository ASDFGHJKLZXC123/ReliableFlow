# Compatibility re-export. Canonical transition policy lives in app/services/transitions.py.
from app.services.transitions import (
    VALID_TRANSITIONS as _VALID_TRANSITIONS,
    InvalidTransitionError,
    apply_transition,
    is_valid_transition as _is_valid_transition,
)
from app.models.job import JobStatus

__all__ = ["InvalidTransitionError", "apply_transition", "is_valid_transition"]

_ALLOWED_TRANSITIONS = _VALID_TRANSITIONS


def is_valid_transition(current: JobStatus, next_status: JobStatus) -> bool:
    return _is_valid_transition(current, next_status)
