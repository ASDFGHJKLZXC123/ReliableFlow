from fastapi import FastAPI

from app.api.routes.health import router as health_router
from app.api.routes.jobs import router as jobs_router
from app.api.routes.webhook_deliveries import router as webhook_deliveries_router
from app.api.routes.webhook_endpoints import router as webhook_endpoints_router

app = FastAPI(title="ReliableFlow", version="0.1.0")
app.include_router(health_router)
app.include_router(jobs_router)
app.include_router(webhook_endpoints_router)
app.include_router(webhook_deliveries_router)
