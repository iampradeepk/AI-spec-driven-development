from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.domains.feature_models import FeatureStatus


class FeatureCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = None
    jira_reference: str | None = Field(default=None, max_length=100)
    owner: str | None = Field(default=None, max_length=200)
    target_release: str | None = Field(default=None, max_length=100)


class FeatureUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    jira_reference: str | None = Field(default=None, max_length=100)
    owner: str | None = Field(default=None, max_length=200)
    target_release: str | None = Field(default=None, max_length=100)


class FeatureRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    name: str
    description: str | None
    jira_reference: str | None
    owner: str | None
    target_release: str | None
    status: FeatureStatus
    created_by: UUID
    created_at: datetime
    updated_at: datetime
    source_count: int = 0


class FeatureList(BaseModel):
    items: list[FeatureRead]
    total: int
