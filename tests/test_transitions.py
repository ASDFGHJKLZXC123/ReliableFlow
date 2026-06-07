"""Unit tests for job status transition service."""

import pytest

from app.models.job import JobStatus
from app.services.transitions import VALID_TRANSITIONS, is_valid_transition


@pytest.mark.parametrize(
    "from_s,to_s",
    [
        (JobStatus.pending, JobStatus.running),
        (JobStatus.pending, JobStatus.canceled),
        (JobStatus.running, JobStatus.succeeded),
        (JobStatus.running, JobStatus.failed),
        (JobStatus.running, JobStatus.canceled),
        (JobStatus.failed, JobStatus.dead_letter),
        (JobStatus.failed, JobStatus.pending),
    ],
)
def test_valid_transitions(from_s, to_s):
    assert is_valid_transition(from_s, to_s) is True


@pytest.mark.parametrize(
    "from_s,to_s",
    [
        (JobStatus.pending, JobStatus.succeeded),
        (JobStatus.pending, JobStatus.failed),
        (JobStatus.pending, JobStatus.dead_letter),
        (JobStatus.succeeded, JobStatus.pending),
        (JobStatus.succeeded, JobStatus.running),
        (JobStatus.dead_letter, JobStatus.running),
        (JobStatus.canceled, JobStatus.running),
    ],
)
def test_invalid_transitions(from_s, to_s):
    assert is_valid_transition(from_s, to_s) is False


def test_dead_letter_to_pending_is_valid_for_replay():
    # Capstone 5: replay endpoint requires dead_letter -> pending
    assert is_valid_transition(JobStatus.dead_letter, JobStatus.pending) is True


def test_succeeded_and_canceled_have_no_outgoing_transitions():
    for status in (JobStatus.succeeded, JobStatus.canceled):
        assert VALID_TRANSITIONS[status] == set()


def test_all_statuses_covered_in_transitions():
    assert set(VALID_TRANSITIONS.keys()) == set(JobStatus)
