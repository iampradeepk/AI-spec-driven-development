from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.authorization import ApprovalPolicy
from app.core.config import Settings
from app.core.errors import ConflictError, DomainError, NotFoundError
from app.domains.artifact_content import calculate_content_hash
from app.domains.artifact_models import ArtifactType, ArtifactVersionStatus
from app.domains.artifact_repository import ArtifactRepository
from app.domains.feature_service import FeatureService
from app.domains.idempotency import Idempotency
from app.domains.workflow_models import (
    ApprovalDecision,
    ApprovalDecisionType,
    ApprovalRequest,
    ApprovalRequestStatus,
    AuditEvent,
    ReviewComment,
    ReviewCommentStatus,
    WorkflowRun,
    WorkflowRunStatus,
    WorkflowStage,
    WorkflowStep,
    WorkflowStepStatus,
)
from app.domains.workflow_repository import WorkflowRepository
from app.domains.workflow_schemas import (
    ApprovalAction,
    ApprovalDecisionRead,
    ApprovalInbox,
    ApprovalInboxItem,
    ApprovalRequestRead,
    AuditEventList,
    AuditEventRead,
    RejectAction,
    ReviewAction,
    ReviewCommentList,
    ReviewCommentRead,
    WorkflowRead,
    WorkflowStepList,
    WorkflowStepRead,
)

STAGE_ARTIFACT_TYPES = {
    WorkflowStage.FEATURE_BRIEF: ArtifactType.FEATURE_BRIEF,
    WorkflowStage.SPECIFICATION: ArtifactType.SPECIFICATION,
    WorkflowStage.PLAN: ArtifactType.IMPLEMENTATION_PLAN,
    WorkflowStage.TASKS: ArtifactType.TASK_LIST,
}


class WorkflowService:
    def __init__(self, session: AsyncSession, settings: Settings):
        self.session = session
        self.settings = settings
        self.repository = WorkflowRepository(session)
        self.artifacts = ArtifactRepository(session)
        self.policy = ApprovalPolicy(settings)

    @staticmethod
    def to_read(run: WorkflowRun) -> WorkflowRead:
        return WorkflowRead.model_validate(run)

    async def _run(self, workflow_id: UUID, *, lock: bool = False) -> WorkflowRun:
        run = await self.repository.get_run(workflow_id, lock=lock)
        if run is None:
            raise NotFoundError("WorkflowRun", workflow_id)
        return run

    async def start(self, feature_id: UUID, user_id: UUID, key: str) -> WorkflowRead:
        idem = Idempotency(self.session, user_id, f"workflow:start:{feature_id}", key, {})
        replay = await idem.replay()
        if replay is not None:
            return WorkflowRead.model_validate(replay)
        await FeatureService(self.session).get_model(feature_id)
        if await self.repository.get_for_feature(feature_id) is not None:
            raise ConflictError("WORKFLOW_ALREADY_EXISTS", "This feature already has a workflow")
        template = await self.repository.active_template()
        if template is None or not template.steps:
            raise DomainError(
                "WORKFLOW_TEMPLATE_UNAVAILABLE", "No active workflow template is configured", 503
            )
        run = WorkflowRun(
            feature_id=feature_id,
            workflow_template_id=template.id,
            current_stage=template.steps[0].stage,
            status=WorkflowRunStatus.ACTIVE,
        )
        self.session.add(run)
        await self.session.flush()
        for template_step in template.steps:
            self.session.add(
                WorkflowStep(
                    workflow_run_id=run.id,
                    stage=template_step.stage,
                    sequence_number=template_step.sequence_number,
                    status=(
                        WorkflowStepStatus.AVAILABLE
                        if template_step.sequence_number == 1
                        else WorkflowStepStatus.LOCKED
                    ),
                    started_at=(datetime.now(UTC) if template_step.sequence_number == 1 else None),
                )
            )
        self._audit(
            feature_id,
            user_id,
            "WORKFLOW_STARTED",
            "WORKFLOW",
            run.id,
            {"template_version": template.version},
        )
        await self.session.flush()
        run = await self._run(run.id)
        response = self.to_read(run)
        idem.remember(response.model_dump(mode="json"))
        await self.session.commit()
        return response

    async def get(self, workflow_id: UUID) -> WorkflowRead:
        return self.to_read(await self._run(workflow_id))

    async def for_feature(self, feature_id: UUID) -> WorkflowRead | None:
        await FeatureService(self.session).get_model(feature_id)
        run = await self.repository.get_for_feature(feature_id)
        return self.to_read(run) if run else None

    async def steps(self, workflow_id: UUID) -> WorkflowStepList:
        run = await self._run(workflow_id)
        return WorkflowStepList(
            items=[WorkflowStepRead.model_validate(step) for step in run.steps],
            total=len(run.steps),
        )

    async def submit(self, version_id: UUID, user_id: UUID, key: str) -> ApprovalRequestRead:
        idem = Idempotency(self.session, user_id, f"review:submit:{version_id}", key, {})
        replay = await idem.replay()
        if replay is not None:
            return ApprovalRequestRead.model_validate(replay)
        version = await self.artifacts.get_version(version_id, lock=True)
        if version is None:
            raise NotFoundError("ArtifactVersion", version_id)
        artifact = await self.artifacts.get(version.artifact_id, lock=True)
        if artifact is None:
            raise NotFoundError("Artifact", version.artifact_id)
        run = await self.repository.get_for_feature(artifact.feature_id, lock=True)
        if run is None:
            raise ConflictError("WORKFLOW_NOT_STARTED", "Start the feature workflow before review")
        if run.status != WorkflowRunStatus.ACTIVE:
            raise ConflictError("INVALID_TRANSITION", "The workflow is not active")
        step = self._current_step(run)
        if STAGE_ARTIFACT_TYPES[step.stage] != artifact.artifact_type:
            raise ConflictError(
                "INVALID_TRANSITION", "The artifact does not belong to the current workflow stage"
            )
        if (
            artifact.active_version_id != version.id
            or version.status != ArtifactVersionStatus.DRAFT
        ):
            raise ConflictError("INVALID_TRANSITION", "Only the active draft can be submitted")
        if step.status not in (WorkflowStepStatus.AVAILABLE, WorkflowStepStatus.CHANGES_REQUESTED):
            raise ConflictError(
                "INVALID_TRANSITION", "The current workflow step cannot be submitted"
            )
        dependencies = await self.artifacts.list_dependencies(version.id)
        dependency_versions = await self.artifacts.get_versions(
            [item.depends_on_artifact_version_id for item in dependencies]
        )
        if any(item.status != ArtifactVersionStatus.APPROVED for item in dependency_versions):
            raise ConflictError(
                "UNAPPROVED_DEPENDENCY", "All artifact dependencies must be approved"
            )
        request = ApprovalRequest(
            artifact_version_id=version.id,
            status=ApprovalRequestStatus.PENDING,
            requested_by=user_id,
        )
        self.session.add(request)
        version.status = ArtifactVersionStatus.REVIEW_PENDING
        step.status = WorkflowStepStatus.REVIEW_PENDING
        step.output_artifact_version_id = version.id
        step.input_artifact_version_ids = [
            str(item.depends_on_artifact_version_id) for item in dependencies
        ]
        self._audit(
            artifact.feature_id,
            user_id,
            "ARTIFACT_SUBMITTED",
            "ARTIFACT_VERSION",
            version.id,
            {"content_hash": version.content_hash},
        )
        await self.session.flush()
        response = ApprovalRequestRead.model_validate(request)
        idem.remember(response.model_dump(mode="json"))
        await self.session.commit()
        return response

    async def approve(
        self, version_id: UUID, data: ApprovalAction, user_id: UUID, key: str
    ) -> ApprovalDecisionRead:
        return await self._decide(
            version_id,
            ApprovalDecisionType.APPROVED,
            data.content_hash,
            data.comment,
            None,
            user_id,
            key,
        )

    async def request_changes(
        self, version_id: UUID, data: ReviewAction, user_id: UUID, key: str
    ) -> ApprovalDecisionRead:
        return await self._decide(
            version_id,
            ApprovalDecisionType.CHANGES_REQUESTED,
            None,
            data.comment,
            data.section_reference,
            user_id,
            key,
        )

    async def reject(
        self, version_id: UUID, data: RejectAction, user_id: UUID, key: str
    ) -> ApprovalDecisionRead:
        return await self._decide(
            version_id, ApprovalDecisionType.REJECTED, None, data.comment, None, user_id, key
        )

    async def _decide(
        self,
        version_id: UUID,
        decision_type: ApprovalDecisionType,
        supplied_hash: str | None,
        comment: str | None,
        section_reference: str | None,
        user_id: UUID,
        key: str,
    ) -> ApprovalDecisionRead:
        payload = {
            "decision": decision_type,
            "content_hash": supplied_hash,
            "comment": comment,
            "section_reference": section_reference,
        }
        idem = Idempotency(self.session, user_id, f"review:decide:{version_id}", key, payload)
        replay = await idem.replay()
        if replay is not None:
            return ApprovalDecisionRead.model_validate(replay)
        if not self.policy.can_review(user_id) or (
            decision_type == ApprovalDecisionType.APPROVED and not self.policy.can_approve(user_id)
        ):
            raise DomainError(
                "FORBIDDEN", "The current user cannot perform this review action", 403
            )
        version = await self.artifacts.get_version(version_id, lock=True)
        if version is None:
            raise NotFoundError("ArtifactVersion", version_id)
        artifact = await self.artifacts.get(version.artifact_id, lock=True)
        if artifact is None:
            raise NotFoundError("Artifact", version.artifact_id)
        pair = await self.repository.get_step_for_version(version_id)
        request = await self.repository.pending_request(version_id, lock=True)
        if (
            pair is None
            or request is None
            or version.status != ArtifactVersionStatus.REVIEW_PENDING
        ):
            raise ConflictError("INVALID_TRANSITION", "The artifact version is not awaiting review")
        run = await self._run(pair[0].id, lock=True)
        step = next(
            (item for item in run.steps if item.output_artifact_version_id == version_id),
            None,
        )
        if step is None:
            raise ConflictError("INVALID_TRANSITION", "The workflow output is inconsistent")
        if step.status != WorkflowStepStatus.REVIEW_PENDING:
            raise ConflictError("INVALID_TRANSITION", "The workflow step is not awaiting review")
        calculated_hash = calculate_content_hash(
            version.structured_content_json,
            version.markdown_content,
            version.schema_version,
            version.renderer_version,
        )
        if calculated_hash != version.content_hash or (
            supplied_hash is not None and supplied_hash != calculated_hash
        ):
            raise ConflictError(
                "HASH_MISMATCH", "The approval hash does not match the immutable artifact content"
            )
        now = datetime.now(UTC)
        decision = ApprovalDecision(
            approval_request_id=request.id,
            artifact_version_id=version.id,
            decision=decision_type,
            comments=comment,
            decided_by=user_id,
            content_hash=calculated_hash,
        )
        self.session.add(decision)
        request.status = ApprovalRequestStatus.RESOLVED
        request.resolved_at = now
        if decision_type == ApprovalDecisionType.APPROVED:
            version.status = ArtifactVersionStatus.APPROVED
            step.status = WorkflowStepStatus.COMPLETED
            step.completed_at = now
            next_step = next(
                (
                    candidate
                    for candidate in run.steps
                    if candidate.sequence_number == step.sequence_number + 1
                ),
                None,
            )
            if next_step is None:
                run.status = WorkflowRunStatus.COMPLETED
                run.completed_at = now
            else:
                next_step.status = WorkflowStepStatus.AVAILABLE
                next_step.started_at = now
                run.current_stage = next_step.stage
        elif decision_type == ApprovalDecisionType.CHANGES_REQUESTED:
            version.status = ArtifactVersionStatus.CHANGES_REQUESTED
            step.status = WorkflowStepStatus.CHANGES_REQUESTED
            self.session.add(
                ReviewComment(
                    artifact_version_id=version.id,
                    author_id=user_id,
                    section_reference=section_reference,
                    comment=comment or "Changes requested",
                    status=ReviewCommentStatus.OPEN,
                )
            )
        else:
            version.status = ArtifactVersionStatus.REJECTED
            step.status = WorkflowStepStatus.REJECTED
            run.status = WorkflowRunStatus.PAUSED
        self._audit(
            artifact.feature_id,
            user_id,
            f"ARTIFACT_{decision_type.value}",
            "ARTIFACT_VERSION",
            version.id,
            {"content_hash": calculated_hash, "comment": comment},
        )
        await self.session.flush()
        response = ApprovalDecisionRead.model_validate(decision)
        idem.remember(response.model_dump(mode="json"))
        await self.session.commit()
        return response

    async def restart(
        self, workflow_id: UUID, step_id: UUID, user_id: UUID, key: str
    ) -> WorkflowStepRead:
        idem = Idempotency(self.session, user_id, f"workflow:restart:{step_id}", key, {})
        replay = await idem.replay()
        if replay is not None:
            return WorkflowStepRead.model_validate(replay)
        run = await self._run(workflow_id, lock=True)
        step = next((item for item in run.steps if item.id == step_id), None)
        if step is None:
            raise NotFoundError("WorkflowStep", step_id)
        if run.status != WorkflowRunStatus.PAUSED or step.status != WorkflowStepStatus.REJECTED:
            raise ConflictError(
                "INVALID_TRANSITION", "Only the rejected current stage can be restarted"
            )
        run.status = WorkflowRunStatus.ACTIVE
        step.status = WorkflowStepStatus.AVAILABLE
        step.output_artifact_version_id = None
        step.completed_at = None
        self._audit(
            run.feature_id,
            user_id,
            "WORKFLOW_STAGE_RESTARTED",
            "WORKFLOW_STEP",
            step.id,
            {"stage": str(step.stage)},
        )
        await self.session.flush()
        response = WorkflowStepRead.model_validate(step)
        idem.remember(response.model_dump(mode="json"))
        await self.session.commit()
        return response

    async def inbox(self) -> ApprovalInbox:
        rows = await self.repository.inbox()
        items = [
            ApprovalInboxItem(
                request=ApprovalRequestRead.model_validate(request),
                artifact_title=artifact.title,
                artifact_type=artifact.artifact_type.value,
                version_number=version.version_number,
                content_hash=version.content_hash,
            )
            for request, version, artifact in rows
        ]
        return ApprovalInbox(items=items, total=len(items))

    async def comments(self, version_id: UUID) -> ReviewCommentList:
        if await self.artifacts.get_version(version_id) is None:
            raise NotFoundError("ArtifactVersion", version_id)
        items = await self.repository.comments(version_id)
        return ReviewCommentList(
            items=[ReviewCommentRead.model_validate(item) for item in items], total=len(items)
        )

    async def audit(self, feature_id: UUID) -> AuditEventList:
        await FeatureService(self.session).get_model(feature_id)
        items = await self.repository.audit_events(feature_id)
        return AuditEventList(
            items=[AuditEventRead.model_validate(item) for item in items], total=len(items)
        )

    @staticmethod
    def _current_step(run: WorkflowRun) -> WorkflowStep:
        step = next((item for item in run.steps if item.stage == run.current_stage), None)
        if step is None:
            raise ConflictError("INVALID_TRANSITION", "The workflow current stage is inconsistent")
        return step

    def _audit(
        self,
        feature_id: UUID,
        actor_id: UUID | None,
        event_type: str,
        aggregate_type: str,
        aggregate_id: UUID,
        data: dict[str, Any],
    ) -> None:
        self.session.add(
            AuditEvent(
                feature_id=feature_id,
                actor_id=actor_id,
                event_type=event_type,
                aggregate_type=aggregate_type,
                aggregate_id=aggregate_id,
                data_json=data,
            )
        )
