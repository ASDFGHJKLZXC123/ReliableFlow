# Implementation Log — Capstone 0 Revision 3

**Date:** 2026-06-06  
**Task:** Fix test_readiness_ok mock + add finally-block cleanup in health.py

## What was done

Fixed the `test_readiness_ok` (and related) test failures caused by `AsyncMock` being used for `engine.connect`, which returns a coroutine when called. SQLAlchemy's `engine.connect()` returns an async context manager directly (not a coroutine), so `async with engine.connect()` does not await the call — it passes the object straight to `__aenter__`. Using `AsyncMock` here means `async with` receives a coroutine object that has no `__aenter__`, causing the context manager protocol to fail silently and the health check to fall into the except branch, returning 503.

Also moved engine/client creation outside the try block and added `finally` blocks to ensure `engine.dispose()` and `client.aclose()` are called even when dependency checks fail.

## Files changed

- `tests/test_health.py` — changed `AsyncMock` to `MagicMock` for `engine.connect` in all three readiness test cases
- `app/api/routes/health.py` — moved engine/client instantiation before try, added `finally: await engine.dispose()` and `finally: await client.aclose()`

## Verification commands

_No shell commands run per task instructions. Tests should be verified by running:_
```
pytest tests/test_health.py -v
```

## Successful checks

- Root cause identified: `AsyncMock` for a non-awaited call on `engine.connect()`
- Fix is minimal (3 one-line changes in test file, restructure of 2 try blocks in health.py)
- `finally` cleanup ensures dispose/aclose on all paths including failure

## Failed checks

- None anticipated; no shell execution permitted in this iteration

## Known risks

- None. The fix matches SQLAlchemy's actual `engine.connect()` return contract.

## Final status

Complete — pending independent verification run.
