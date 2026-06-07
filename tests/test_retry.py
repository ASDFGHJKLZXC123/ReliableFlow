from datetime import datetime, timedelta, timezone

import pytest

from app.services.retry import (
    RETRY_DELAYS_SECONDS,
    calculate_next_run_after,
    calculate_retry_delay_seconds,
    should_dead_letter,
)

NOW = datetime(2024, 1, 1, 12, 0, 0, tzinfo=timezone.utc)


class TestCalculateRetryDelaySeconds:
    def test_attempt_1_uses_first_delay(self):
        assert calculate_retry_delay_seconds(1) == RETRY_DELAYS_SECONDS[0]

    def test_attempt_2_uses_second_delay(self):
        assert calculate_retry_delay_seconds(2) == RETRY_DELAYS_SECONDS[1]

    def test_attempt_beyond_table_clamps_to_last(self):
        last = RETRY_DELAYS_SECONDS[-1]
        assert calculate_retry_delay_seconds(100) == last

    def test_jitter_added(self):
        base = RETRY_DELAYS_SECONDS[0]
        assert calculate_retry_delay_seconds(1, jitter_seconds=10) == base + 10

    def test_zero_attempt_raises(self):
        with pytest.raises(ValueError, match="attempt_number"):
            calculate_retry_delay_seconds(0)

    def test_negative_attempt_raises(self):
        with pytest.raises(ValueError, match="attempt_number"):
            calculate_retry_delay_seconds(-1)

    def test_negative_jitter_raises(self):
        with pytest.raises(ValueError, match="jitter_seconds"):
            calculate_retry_delay_seconds(1, jitter_seconds=-1)

    def test_deterministic(self):
        assert calculate_retry_delay_seconds(2) == calculate_retry_delay_seconds(2)


class TestCalculateNextRunAfter:
    def test_returns_now_plus_delay(self):
        delay = calculate_retry_delay_seconds(1)
        result = calculate_next_run_after(1, NOW)
        assert result == NOW + timedelta(seconds=delay)

    def test_jitter_reflected(self):
        result_plain = calculate_next_run_after(1, NOW)
        result_jittered = calculate_next_run_after(1, NOW, jitter_seconds=5)
        assert result_jittered == result_plain + timedelta(seconds=5)


class TestShouldDeadLetter:
    def test_below_max_returns_false(self):
        assert should_dead_letter(4, max_attempts=5) is False

    def test_at_max_returns_true(self):
        assert should_dead_letter(5, max_attempts=5) is True

    def test_above_max_returns_true(self):
        assert should_dead_letter(6, max_attempts=5) is True

    def test_default_max_attempts_is_5(self):
        assert should_dead_letter(5) is True
        assert should_dead_letter(4) is False
