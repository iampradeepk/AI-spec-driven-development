from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.domains.workflow_models import (
    ApprovalDecisionType,
    ApprovalRequestStatus,
    ReviewCommentStatus,
    WorkflowRunStatus,
    WorkflowStage,
    WorkflowStepStatus,
)


class WorkflowStepRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workflow_run_id: UUID
    stage: WorkflowStage
    sequence_number: int
    status: WorkflowStepStatus
    input_artifact_version_ids: list[str]
    output_artifact_version_id: UUID | None
    started_at: datetime | None
    completed_at: datetime | None
    error_message: str | None


class WorkflowRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    feature_id: UUID
    workflow_template_id: UUID
    current_stage: WorkflowStage
    status: WorkflowRunStatus
    started_at: datetime
    completed_at: datetime | None
    updated_at: datetime
    steps: list[WorkflowStepRead]


class WorkflowStepList(BaseModel):
    items: list[WorkflowStepRead]
    total: int


class ApprovalAction(BaseModel):
    content_hash: str = Field(min_length=71, max_length=71)
    comment: str | None = Field(default=None, max_length=5000)


class ReviewAction(BaseModel):
    comment: str = Field(min_length=1, max_length=5000)
    section_reference: str | None = Field(default=None, max_length=255)


class RejectAction(BaseModel):
    comment: str | None = Field(default=None, max_length=5000)


class ApprovalRequestRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    artifact_version_id: UUID
    status: ApprovalRequestStatus
    requested_by: UUID
    requested_at: datetime
    resolved_at: datetime | None


class ApprovalDecisionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    approval_request_id: UUID
    artifact_version_id: UUID
    decision: ApprovalDecisionType
    comments: str | None
    decided_by: UUID
    content_hash: str
    decided_at: datetime


class ReviewCommentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    artifact_version_id: UUID
    author_id: UUID
    section_reference: str | None
    comment: str
    status: ReviewCommentStatus
    created_at: datetime
    resolved_at: datetime | None


class ReviewCommentList(BaseModel):
    items: list[ReviewCommentRead]
    total: int


class ApprovalInboxItem(BaseModel):
    request: ApprovalRequestRead
    artifact_title: str
    artifact_type: str
    version_number: int
    content_hash: str


class ApprovalInbox(BaseModel):
    items: list[ApprovalInboxItem]
    total: int


class AuditEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    feature_id: UUID
    actor_id: UUID | None
    event_type: str
    aggregate_type: str
    aggregate_id: UUID
    data_json: dict[str, object]
    created_at: datetime


class AuditEventList(BaseModel):
    items: list[AuditEventRead]
    total: int
