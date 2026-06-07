# ReliableFlow Architecture

## Components

| Component  | Path                  | Role                                      |
|------------|-----------------------|-------------------------------------------|
| API        | `app/main.py`         | FastAPI entrypoint; mounts all routers    |
| Config     | `app/core/config.py`  | Pydantic-settings; reads `.env`           |
| DB base    | `app/db/base.py`      | SQLAlchemy `DeclarativeBase`              |
| DB session | `app/db/session.py`   | Async engine + session factory            |
| Health     | `app/api/routes/health.py` | `/health/live` and `/health/ready`   |
| Worker     | `app/workers/main.py` | Placeholder — job processing (future)     |
| Scheduler  | `app/scheduler/main.py` | Placeholder — cron jobs (future)        |
| Migrations | `alembic/`            | Async Alembic env wired to `Base.metadata`|

## Health Endpoints

- `GET /health/live` — always returns `{"status": "ok"}`. Used by container liveness probes.
- `GET /health/ready` — attempts PostgreSQL (`SELECT 1`) and Redis (`PING`) with 2-second timeouts. Returns per-dependency status. Used by readiness probes.

## Data Stores

- **PostgreSQL 16** — primary relational store (async via `asyncpg`).
- **Redis 7** — queue backend and cache (async via `redis-py`).

## Future Boundaries

Workers, scheduler, webhook delivery, tenant models, auth, and migrations are out of scope for Capstone 0 and will be added in subsequent milestones.
