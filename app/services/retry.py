from datetime import datetime, timedelta

RETRY_DELAYS_SECONDS = (30, 120, 300, 900)


def calculate_retry_delay_seconds(attempt_number: int, jitter_seconds: int = 0) -> int:
    if attempt_number < 1:
        raise ValueError("attempt_number must be >= 1")
    if jitter_seconds < 0:
        raise ValueError("jitter_seconds must be >= 0")
    index = min(attempt_number - 1, len(RETRY_DELAYS_SECONDS) - 1)
    return RETRY_DELAYS_SECONDS[index] + jitter_seconds


def calculate_next_run_after(
    attempt_number: int, now: datetime, jitter_seconds: int = 0
) -> datetime:
    delay = calculate_retry_delay_seconds(attempt_number, jitter_seconds)
    return now + timedelta(seconds=delay)


def should_dead_letter(attempt_count: int, max_attempts: int = 5) -> bool:
    return attempt_count >= max_attempts
