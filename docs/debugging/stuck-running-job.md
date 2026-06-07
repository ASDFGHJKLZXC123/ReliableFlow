# Stuck Running Job Recovery

## Symptom

After an abrupt worker process crash (OOM kill in Docker), several jobs were left in the
`running` state indefinitely.  No retry was attempted and the jobs never appeared in the
dead-letter view.  A queue restart was required to unblock them manually.

## Root cause

The worker claims a job by setting `status = running` and advancing `locked_until` by
a fixed lease window.  When the process dies abruptly, `locked_until` is never cleared.
Without a recovery pass, the job stays in `running` permanently: it is ineligible for
the normal `pending` queue and no code resets it.

## Fix

`recover_stuck_jobs` in `app/services/worker.py` scans for jobs where
`status = running` **and** `locked_until < now`.  Any such job has outlasted its lease,
meaning the worker that held it is no longer alive or functioning.  The function resets
each matched job's status back to `pending` and clears `locked_until`, allowing the
normal worker loop to pick it up and retry it subject to its existing retry counter and
backoff settings.

## Test added

`tests/test_worker.py` covers `recover_stuck_jobs` directly, asserting that a job with
`status=running` and an expired `locked_until` is reset to `pending`.

## Lesson learned

Lease-based locking is simpler and more reliable than live-worker registries: a crashed
worker's lease expires automatically, and a single time-based query is enough to find
and recover all abandoned jobs without tracking which workers are still alive.
