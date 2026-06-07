import logging
import time

from fastapi import FastAPI, Request
from fastapi.responses import Response

from app.api.routes.dead_letter import router as dead_letter_router
from app.api.routes.health import router as health_router
from app.api.routes.jobs import router as jobs_router
from app.api.routes.metrics import router as metrics_router
from app.api.routes.schedules import router as schedules_router
from app.api.routes.webhook_deliveries import router as webhook_deliveries_router
from app.api.routes.webhook_endpoints import router as webhook_endpoints_router
from app.core.logging import configure_logging, log_event
from app.core.request_context import new_request_id, reset_request_id, set_request_id

configure_logging()

logger = logging.getLogger(__name__)

app = FastAPI(title="ReliableFlow", version="0.1.0")
app.include_router(health_router)
app.include_router(jobs_router)
app.include_router(webhook_endpoints_router)
app.include_router(webhook_deliveries_router)
app.include_router(schedules_router)
app.include_router(dead_letter_router)
app.include_router(metrics_router)


@app.middleware("http")
async def request_id_middleware(request: Request, call_next) -> Response:
    incoming = request.headers.get("X-Request-ID", "").strip()
    rid = incoming if incoming else new_request_id()
    token = set_request_id(rid)
    start = time.monotonic()
    status_code = 500
    try:
        response: Response = await call_next(request)
        status_code = response.status_code
        duration_ms = round((time.monotonic() - start) * 1000, 2)
        log_event(
            logger,
            "request_completed",
            method=request.method,
            path=request.url.path,
            status_code=status_code,
            duration_ms=duration_ms,
        )
        response.headers["X-Request-ID"] = rid
        return response
    except Exception:
        duration_ms = round((time.monotonic() - start) * 1000, 2)
        log_event(
            logger,
            "request_completed",
            method=request.method,
            path=request.url.path,
            status_code=500,
            duration_ms=duration_ms,
        )
        raise
    finally:
        reset_request_id(token)
