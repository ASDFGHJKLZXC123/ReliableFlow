import re
import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, field_validator

from app.models.job import JobStatus

_JOB_TYPE_RE = re.compile(r"^[a-zA-Z0-9_.-]{1,200}$")


class JobCreate(BaseModel):
    job_type: str
    payload: dict[str, Any]
    idempotency_key: str | None = None
    run_after: datetime | None = None

    @field_validator("idempotency_key")
    @classmethod
    def validate_idempotency_key(cls, v: str | None) -> str | None:
        if v is not None:
            if len(v) == 0:
                raise ValueError("idempotency_key must not be empty if provided")
            if len(v) > 255:
                raise ValueError("idempotency_key must be 255 characters or fewer")
        return v

    @field_validator("job_type")
    @classmethod
    def validate_job_type(cls, v: str) -> str:
        if not _JOB_TYPE_RE.match(v):
            raise ValueError(
                "job_type must be 1-200 characters and contain only letters, digits, underscores, hyphens, or dots"
            )
        return v

    @field_validator("payload")
    @classmethod
    def validate_payload_non_empty(cls, v: dict[str, Any]) -> dict[str, Any]:
        if not v:
            raise ValueError("payload must not be empty")
        return v


class JobRead(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    job_type: str
    status: JobStatus
    payload: dict[str, Any] | None
    idempotency_key: str | None = None
    run_after: datetime | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class JobListRead(BaseModel):
    items: list[JobRead]
    total: int
