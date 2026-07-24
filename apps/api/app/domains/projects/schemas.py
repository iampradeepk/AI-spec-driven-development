from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = None
    owner: str | None = Field(default=None, max_length=200)
    business_context: str | None = None
    technology_stack: str | None = None


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    owner: str | None = Field(default=None, max_length=200)
    business_context: str | None = None
    technology_stack: str | None = None


class ProjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    description: str | None
    owner: str | None
    business_context: str | None
    technology_stack: str | None
    created_by: UUID
    created_at: datetime
    updated_at: datetime
    feature_count: int = 0


class ProjectList(BaseModel):
    items: list[ProjectRead]
    total: int
