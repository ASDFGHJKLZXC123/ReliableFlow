import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel


class AuditEventRead(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    actor_type: str
    actor_id: uuid.UUID | None
    event_type: str
    entity_type: str
    entity_id: uuid.UUID
    metadata_json: dict[str, Any] | None
    created_at: datetime

    model_config = {"from_attributes": True}
