from datetime import datetime, timezone

from croniter import croniter


def compute_next_run(cron_expression: str, from_dt: datetime) -> datetime:
    """Return the next scheduled run strictly after from_dt.

    Uses from_dt as the base (not now()) so repeated calls from the same
    scheduled_run_time always produce the same next value -- no drift.
    """
    itr = croniter(cron_expression, from_dt)
    nxt = itr.get_next(datetime)
    if nxt.tzinfo is None:
        nxt = nxt.replace(tzinfo=timezone.utc)
    return nxt
