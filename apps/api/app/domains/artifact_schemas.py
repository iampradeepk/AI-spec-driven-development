from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.domains.artifact_models import ArtifactType, ArtifactVersionStatus, CreatedByType


class ArtifactContentInput(BaseModel):
    structured_content: dict[str, Any]
    markdown_content: str | None = None
    dependency_version_ids: list[UUID] = Field(default_factory=list)


class ArtifactCreate(ArtifactContentInput):
    artifact_type: ArtifactType
    title: str = Field(min_length=1, max_length=255)


class ArtifactRevisionCreate(ArtifactContentInput):
    pass


class ArtifactVersionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    artifact_id: UUID
    version_number: int
    status: ArtifactVersionStatus
    markdown_content: str
    structured_content_json: dict[str, Any]
    content_hash: str
    schema_version: str
    renderer_version: str
    created_by_type: CreatedByType
    created_by_id: UUID | None
    llm_run_id: UUID | None
    created_at: datetime


class ArtifactRead(BaseModel):
    id: UUID
    project_id: UUID
    feature_id: UUID
    artifact_type: ArtifactType
    title: str
    active_version_id: UUID | None
    active_version: ArtifactVersionRead | None
    created_at: datetime
    updated_at: datetime


class ArtifactList(BaseModel):
    items: list[ArtifactRead]
    total: int


class ArtifactVersionList(BaseModel):
    items: list[ArtifactVersionRead]
    total: int


class ArtifactDependencyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    artifact_version_id: UUID
    depends_on_artifact_version_id: UUID
    dependency_type: str
    created_at: datetime


class ArtifactDependencyList(BaseModel):
    items: list[ArtifactDependencyRead]
    total: int


class TraceabilityRow(BaseModel):
    acceptance_criterion_id: str
    acceptance_criterion: str
    requirement_ids: list[str]
    plan_step_ids: list[str]
    task_ids: list[str]


class TraceabilityRead(BaseModel):
    brief_version_id: UUID
    specification_version_id: UUID
    plan_version_id: UUID
    task_version_id: UUID
    complete: bool
    rows: list[TraceabilityRow]
