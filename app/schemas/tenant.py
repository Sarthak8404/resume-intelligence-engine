
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class TenantResponse(BaseModel):
    id: UUID
    name: str
    is_active: bool
    created_at: datetime

class TenantCreate(BaseModel):
    name: str = Field(min_length=2, max_length=255)