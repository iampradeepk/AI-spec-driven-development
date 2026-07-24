from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.domains.artifact_models import Artifact, ArtifactVersion
from app.domains.workflow_models import (
    ApprovalRequest,
    ApprovalRequestStatus,
    AuditEvent,
    IdempotencyRecord,
    ReviewComment,
    WorkflowRun,
    WorkflowStep,
    WorkflowTemplate,
)


class WorkflowRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def active_template(self) -> WorkflowTemplate | None:
        result = await self.session.execute(
            select(WorkflowTemplate)
            .options(selectinload(WorkflowTemplate.steps))
            .where(WorkflowTemplate.active.is_(True))
            .order_by(WorkflowTemplate.version.desc())
        )
        return result.scalars().first()

    async def get_run(self, workflow_id: UUID, *, lock: bool = False) -> WorkflowRun | None:
        query = (
            select(WorkflowRun)
            .options(selectinload(WorkflowRun.steps))
            .where(WorkflowRun.id == workflow_id)
        )
        if lock:
            query = query.with_for_update()
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def get_for_feature(self, feature_id: UUID, *, lock: bool = False) -> WorkflowRun | None:
        query = (
            select(WorkflowRun)
            .options(selectinload(WorkflowRun.steps))
            .where(WorkflowRun.feature_id == feature_id)
        )
        if lock:
            query = query.with_for_update()
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def get_step_for_version(
        self, version_id: UUID, *, lock: bool = False
    ) -> tuple[WorkflowRun, WorkflowStep] | None:
        query = (
            select(WorkflowStep)
            .where(WorkflowStep.output_artifact_version_id == version_id)
            .options(selectinload(WorkflowStep.workflow_run).selectinload(WorkflowRun.steps))
        )
        if lock:
            query = query.with_for_update()
        step = (await self.session.execute(query)).scalar_one_or_none()
        return (step.workflow_run, step) if step else None

    async def pending_request(
        self, version_id: UUID, *, lock: bool = False
    ) -> ApprovalRequest | None:
        query = select(ApprovalRequest).where(
            ApprovalRequest.artifact_version_id == version_id,
            ApprovalRequest.status == ApprovalRequestStatus.PENDING,
        )
        if lock:
            query = query.with_for_update()
        return (await self.session.execute(query)).scalar_one_or_none()

    async def inbox(self) -> list[tuple[ApprovalRequest, ArtifactVersion, Artifact]]:
        result = await self.session.execute(
            select(ApprovalRequest, ArtifactVersion, Artifact)
            .join(ArtifactVersion, ArtifactVersion.id == ApprovalRequest.artifact_version_id)
            .join(Artifact, Artifact.id == ArtifactVersion.artifact_id)
            .where(ApprovalRequest.status == ApprovalRequestStatus.PENDING)
            .order_by(ApprovalRequest.requested_at)
        )
        return list(result.tuples().all())

    async def comments(self, version_id: UUID) -> list[ReviewComment]:
        result = await self.session.scalars(
            select(ReviewComment)
            .where(ReviewComment.artifact_version_id == version_id)
            .order_by(ReviewComment.created_at)
        )
        return list(result.all())

    async def audit_events(self, feature_id: UUID) -> list[AuditEvent]:
        result = await self.session.scalars(
            select(AuditEvent)
            .where(AuditEvent.feature_id == feature_id)
            .order_by(AuditEvent.created_at.desc())
        )
        return list(result.all())

    async def idempotency(self, user_id: UUID, scope: str, key: str) -> IdempotencyRecord | None:
        result = await self.session.execute(
            select(IdempotencyRecord).where(
                IdempotencyRecord.user_id == user_id,
                IdempotencyRecord.command_scope == scope,
                IdempotencyRecord.idempotency_key == key,
            )
        )
        return result.scalar_one_or_none()
