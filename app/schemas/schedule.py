import uuid
from datetime import datetime
from typing import Any

from croniter import croniter
from pydantic import BaseModel, field_validator


def _validate_cron(v: str) -> str:
    if not croniter.is_valid(v):
        raise ValueError(f"Invalid cron expression: {v!r}")
    return v


class ScheduleCreate(BaseModel):
    name: str
    job_type: str
    cron_expression: str
    payload_template_json: dict[str, Any]
    is_active: bool = True

    @field_validator("cron_expression")
    @classmethod
    def validate_cron(cls, v: str) -> str:
        return _validate_cron(v)


class ScheduleUpdate(BaseModel):
    name: str | None = None
    cron_expression: str | None = None
    payload_template_json: dict[str, Any] | None = None
    is_active: bool | None = None

    @field_validator("cron_expression")
    @classmethod
    def validate_cron(cls, v: str | None) -> str | None:
        if v is not None:
            return _validate_cron(v)
        return v


class ScheduleRead(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    name: str
    job_type: str
    cron_expression: str
    payload_template_json: dict[str, Any]
    is_active: bool
    last_run_at: datetime | None
    next_run_at: datetime
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ScheduleListRead(BaseModel):
    items: list[ScheduleRead]
    total: int
