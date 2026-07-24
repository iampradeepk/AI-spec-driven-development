from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import CurrentUserId
from app.core.config import Settings, get_settings
from app.db.session import get_session
from app.domains.workflow_schemas import (
    ApprovalAction,
    ApprovalDecisionRead,
    ApprovalInbox,
    ApprovalRequestRead,
    AuditEventList,
    RejectAction,
    ReviewAction,
    ReviewCommentList,
    WorkflowRead,
    WorkflowStepList,
    WorkflowStepRead,
)
from app.domains.workflow_service import WorkflowService

router = APIRouter(tags=["workflows"])
Session = Annotated[AsyncSession, Depends(get_session)]
SettingsDep = Annotated[Settings, Depends(get_settings)]
IdempotencyKey = Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=255)]


@router.post(
    "/features/{feature_id}/workflows",
    response_model=WorkflowRead,
    status_code=status.HTTP_201_CREATED,
)
async def start_workflow(
    feature_id: UUID,
    session: Session,
    settings: SettingsDep,
    user_id: CurrentUserId,
    idempotency_key: IdempotencyKey,
) -> WorkflowRead:
    return await WorkflowService(session, settings).start(feature_id, user_id, idempotency_key)


@router.get("/features/{feature_id}/workflow", response_model=WorkflowRead | None)
async def get_feature_workflow(
    feature_id: UUID, session: Session, settings: SettingsDep
) -> WorkflowRead | None:
    return await WorkflowService(session, settings).for_feature(feature_id)


@router.get("/workflows/{workflow_id}", response_model=WorkflowRead)
async def get_workflow(workflow_id: UUID, session: Session, settings: SettingsDep) -> WorkflowRead:
    return await WorkflowService(session, settings).get(workflow_id)


@router.get("/workflows/{workflow_id}/steps", response_model=WorkflowStepList)
async def list_workflow_steps(
    workflow_id: UUID, session: Session, settings: SettingsDep
) -> WorkflowStepList:
    return await WorkflowService(session, settings).steps(workflow_id)


@router.post("/artifact-versions/{version_id}/submit-review", response_model=ApprovalRequestRead)
async def submit_review(
    version_id: UUID,
    session: Session,
    settings: SettingsDep,
    user_id: CurrentUserId,
    idempotency_key: IdempotencyKey,
) -> ApprovalRequestRead:
    return await WorkflowService(session, settings).submit(version_id, user_id, idempotency_key)


@router.post("/artifact-versions/{version_id}/approve", response_model=ApprovalDecisionRead)
async def approve(
    version_id: UUID,
    data: ApprovalAction,
    session: Session,
    settings: SettingsDep,
    user_id: CurrentUserId,
    idempotency_key: IdempotencyKey,
) -> ApprovalDecisionRead:
    return await WorkflowService(session, settings).approve(
        version_id, data, user_id, idempotency_key
    )


@router.post("/artifact-versions/{version_id}/request-changes", response_model=ApprovalDecisionRead)
async def request_changes(
    version_id: UUID,
    data: ReviewAction,
    session: Session,
    settings: SettingsDep,
    user_id: CurrentUserId,
    idempotency_key: IdempotencyKey,
) -> ApprovalDecisionRead:
    return await WorkflowService(session, settings).request_changes(
        version_id, data, user_id, idempotency_key
    )


@router.post("/artifact-versions/{version_id}/reject", response_model=ApprovalDecisionRead)
async def reject(
    version_id: UUID,
    data: RejectAction,
    session: Session,
    settings: SettingsDep,
    user_id: CurrentUserId,
    idempotency_key: IdempotencyKey,
) -> ApprovalDecisionRead:
    return await WorkflowService(session, settings).reject(
        version_id, data, user_id, idempotency_key
    )


@router.post("/workflows/{workflow_id}/steps/{step_id}/restart", response_model=WorkflowStepRead)
async def restart_stage(
    workflow_id: UUID,
    step_id: UUID,
    session: Session,
    settings: SettingsDep,
    user_id: CurrentUserId,
    idempotency_key: IdempotencyKey,
) -> WorkflowStepRead:
    return await WorkflowService(session, settings).restart(
        workflow_id, step_id, user_id, idempotency_key
    )


@router.get("/approvals/inbox", response_model=ApprovalInbox)
async def approval_inbox(session: Session, settings: SettingsDep) -> ApprovalInbox:
    return await WorkflowService(session, settings).inbox()


@router.get("/artifact-versions/{version_id}/review-comments", response_model=ReviewCommentList)
async def review_comments(
    version_id: UUID, session: Session, settings: SettingsDep
) -> ReviewCommentList:
    return await WorkflowService(session, settings).comments(version_id)


@router.get("/features/{feature_id}/audit-events", response_model=AuditEventList)
async def audit_events(feature_id: UUID, session: Session, settings: SettingsDep) -> AuditEventList:
    return await WorkflowService(session, settings).audit(feature_id)
