import asyncio

import redis.asyncio as aioredis
from fastapi import APIRouter
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import settings

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/live")
async def liveness() -> dict:
    return {"status": "ok"}


@router.get("/ready")
async def readiness() -> JSONResponse:
    deps: dict[str, str] = {}

    # PostgreSQL check
    engine = create_async_engine(settings.database_url, pool_pre_ping=False)
    try:
        async with asyncio.timeout(2):
            async with engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
        deps["postgres"] = "ok"
    except Exception as exc:
        deps["postgres"] = f"error: {exc}"
    finally:
        await engine.dispose()

    # Redis check
    client = aioredis.from_url(settings.redis_url, socket_connect_timeout=2)
    try:
        async with asyncio.timeout(2):
            await client.ping()
        deps["redis"] = "ok"
    except Exception as exc:
        deps["redis"] = f"error: {exc}"
    finally:
        await client.aclose()

    all_ok = all(v == "ok" for v in deps.values())
    body = {"status": "ok" if all_ok else "degraded", "dependencies": deps}
    return JSONResponse(content=body, status_code=200 if all_ok else 503)
