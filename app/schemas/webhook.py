import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, field_validator


class WebhookEndpointCreate(BaseModel):
    name: str
    url: str
    event_types: list[str]
    is_active: bool = True
    max_attempts: int = 5
    timeout_seconds: int = 10

    @field_validator("url")
    @classmethod
    def validate_url(cls, v: str) -> str:
        if not (v.startswith("http://") or v.startswith("https://")):
            raise ValueError("url must start with http:// or https://")
        return v

    @field_validator("event_types")
    @classmethod
    def validate_event_types(cls, v: list[str]) -> list[str]:
        if not v:
            raise ValueError("event_types must not be empty")
        return v


class WebhookEndpointUpdate(BaseModel):
    name: str | None = None
    url: str | None = None
    event_types: list[str] | None = None
    is_active: bool | None = None
    max_attempts: int | None = None
    timeout_seconds: int | None = None

    @field_validator("url")
    @classmethod
    def validate_url(cls, v: str | None) -> str | None:
        if v is not None and not (v.startswith("http://") or v.startswith("https://")):
            raise ValueError("url must start with http:// or https://")
        return v


class WebhookEndpointRead(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    name: str
    url: str
    secret: str  # masked in list/detail; raw only in creation response
    event_types: list[str]
    is_active: bool
    max_attempts: int
    timeout_seconds: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class WebhookEndpointCreated(WebhookEndpointRead):
    """Returned only on creation; includes raw secret."""

    pass


class WebhookDeliveryRead(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    job_id: uuid.UUID
    endpoint_id: uuid.UUID
    event_type: str
    status: str
    payload_json: dict[str, Any]
    next_attempt_at: datetime
    attempt_count: int
    max_attempts: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class WebhookDeliveryListRead(BaseModel):
    items: list[WebhookDeliveryRead]
    total: int


class WebhookDeliveryAttemptRead(BaseModel):
    id: uuid.UUID
    delivery_id: uuid.UUID
    attempt_number: int
    request_url: str
    request_headers_json: dict[str, Any]
    request_body_hash: str
    response_status_code: int | None
    response_body_preview: str | None
    error_message: str | None
    latency_ms: int | None
    created_at: datetime

    model_config = {"from_attributes": True}
