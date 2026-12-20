from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class KeyCreate(BaseModel):
    client_name: str = Field(min_length=1, max_length=100)
    rate_limit_per_minute: int = Field(default=60, ge=1, le=1_000_000)
    rate_limit_per_hour: int | None = Field(default=None, ge=1)
    
class KeyUpdate(BaseModel):
    rate_limit_per_minute: int | None = Field(default=None, ge=1, le=1_000_000)
    rate_limit_per_hour: int | None = Field(default=None, ge=1)
    
class KeyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    client_name: str
    key_prefix: str
    rate_limit_per_minute: int
    rate_limit_per_hour: int | None
    is_active: bool
    created_at: datetime
    
class KeyCreated(KeyOut):
    api_key: str # the raw key: returned exactly once