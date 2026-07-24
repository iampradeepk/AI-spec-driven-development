from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ConflictError, DomainError, NotFoundError
from app.domains.artifact_content import (
    RENDERER_VERSION,
    SCHEMA_VERSION,
    calculate_content_hash,
    render_markdown,
)
from app.domains.artifact_models import (
    Artifact,
    ArtifactDependency,
    ArtifactVersion,
    ArtifactVersionStatus,
    CreatedByType,
)
from app.domains.artifact_repository import ArtifactRepository
from app.domains.artifact_schemas import (
    ArtifactCreate,
    ArtifactDependencyList,
    ArtifactDependencyRead,
    ArtifactList,
    ArtifactRead,
    ArtifactRevisionCreate,
    ArtifactVersionList,
    ArtifactVersionRead,
    TraceabilityRead,
    TraceabilityRow,
)
from app.domains.feature_service import FeatureService
from app.domains.idempotency import Idempotency
from app.domains.workflow_models import WorkflowRunStatus, WorkflowStepStatus
from app.domains.workflow_repository import WorkflowRepository


class ArtifactService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repository = ArtifactRepository(session)

    def to_read(self, artifact: Artifact) -> ArtifactRead:
        active = (
            ArtifactVersionRead.model_validate(artifact.active_version)
            if artifact.active_version is not None
            else None
        )
        return ArtifactRead(
            id=artifact.id,
            project_id=artifact.project_id,
            feature_id=artifact.feature_id,
            artifact_type=artifact.artifact_type,
            title=artifact.title,
            active_version_id=artifact.active_version_id,
            active_version=active,
            created_at=artifact.created_at,
            updated_at=artifact.updated_at,
        )

    async def get_artifact_model(self, artifact_id: UUID, *, lock: bool = False) -> Artifact:
        artifact = await self.repository.get(artifact_id, lock=lock)
        if artifact is None:
            raise NotFoundError("Artifact", artifact_id)
        return artifact

    async def get_version_model(self, version_id: UUID) -> ArtifactVersion:
        version = await self.repository.get_version(version_id)
        if version is None:
            raise NotFoundError("ArtifactVersion", version_id)
        return version

    async def validate_dependencies(
        self, feature_id: UUID, dependency_ids: list[UUID]
    ) -> list[ArtifactVersion]:
        if len(set(dependency_ids)) != len(dependency_ids):
            raise ConflictError("DUPLICATE_DEPENDENCY", "Dependency version IDs must be unique")
        versions = await self.repository.get_versions(dependency_ids)
        if len(versions) != len(dependency_ids):
            raise DomainError("UNKNOWN_DEPENDENCY", "A dependency version does not exist", 422)
        artifact_ids = {version.artifact_id for version in versions}
        if artifact_ids:
            artifacts = [await self.get_artifact_model(item) for item in artifact_ids]
            if any(item.feature_id != feature_id for item in artifacts):
                raise DomainError(
                    "INVALID_DEPENDENCY_SCOPE",
                    "Feature artifacts may depend only on versions from the same feature",
                    422,
                )
        return versions

    async def create(self, feature_id: UUID, data: ArtifactCreate, user_id: UUID) -> ArtifactRead:
        feature = await FeatureService(self.session).get_model(feature_id)
        if await self.repository.get_by_type(feature_id, data.artifact_type) is not None:
            raise ConflictError(
                "ARTIFACT_ALREADY_EXISTS", "This feature already has the requested artifact type"
            )
        await self.validate_dependencies(feature_id, data.dependency_version_ids)
        artifact = Artifact(
            project_id=feature.project_id,
            feature_id=feature.id,
            artifact_type=data.artifact_type,
            title=data.title,
        )
        await self.repository.create_artifact(artifact)
        version = await self.create_version(
            artifact,
            1,
            data.structured_content,
            data.markdown_content,
            data.dependency_version_ids,
            user_id,
        )
        artifact.active_version_id = version.id
        await self.session.commit()
        return self.to_read(await self.get_artifact_model(artifact.id))

    async def create_version(
        self,
        artifact: Artifact,
        version_number: int,
        structured_content: dict[str, object],
        supplied_markdown: str | None,
        dependency_ids: list[UUID],
        user_id: UUID | None,
        created_by_type: CreatedByType = CreatedByType.HUMAN,
        llm_run_id: UUID | None = None,
    ) -> ArtifactVersion:
        markdown = supplied_markdown or render_markdown(artifact.title, structured_content)
        version = ArtifactVersion(
            artifact_id=artifact.id,
            version_number=version_number,
            status=ArtifactVersionStatus.DRAFT,
            structured_content_json=structured_content,
            markdown_content=markdown,
            schema_version=SCHEMA_VERSION,
            renderer_version=RENDERER_VERSION,
            content_hash=calculate_content_hash(structured_content, markdown),
            created_by_type=created_by_type,
            created_by_id=user_id,
            llm_run_id=llm_run_id,
        )
        await self.repository.create_version(version)
        for dependency_id in dependency_ids:
            self.session.add(
                ArtifactDependency(
                    artifact_version_id=version.id,
                    depends_on_artifact_version_id=dependency_id,
                )
            )
        await self.session.flush()
        return version

    async def create_revision(
        self,
        base_version_id: UUID,
        data: ArtifactRevisionCreate,
        user_id: UUID,
        idempotency_key: str,
    ) -> ArtifactVersionRead:
        idem = Idempotency(
            self.session,
            user_id,
            f"artifact:revision:{base_version_id}",
            idempotency_key,
            data.model_dump(mode="json"),
        )
        replay = await idem.replay()
        if replay is not None:
            return ArtifactVersionRead.model_validate(replay)
        base = await self.get_version_model(base_version_id)
        artifact = await self.get_artifact_model(base.artifact_id, lock=True)
        if artifact.active_version_id != base.id:
            raise ConflictError(
                "STALE_ARTIFACT_VERSION", "Revisions must be based on the active artifact version"
            )
        dependency_ids = data.dependency_version_ids
        if not dependency_ids:
            dependency_ids = [
                item.depends_on_artifact_version_id
                for item in await self.repository.list_dependencies(base.id)
            ]
        await self.validate_dependencies(artifact.feature_id, dependency_ids)
        version = await self.create_version(
            artifact,
            base.version_number + 1,
            data.structured_content,
            data.markdown_content,
            dependency_ids,
            user_id,
        )
        base.status = ArtifactVersionStatus.SUPERSEDED
        artifact.active_version_id = version.id
        workflow = await WorkflowRepository(self.session).get_for_feature(artifact.feature_id)
        if workflow is not None:
            artifact_to_stage = {
                "FEATURE_BRIEF": "FEATURE_BRIEF",
                "SPECIFICATION": "SPECIFICATION",
                "IMPLEMENTATION_PLAN": "PLAN",
                "TASK_LIST": "TASKS",
            }
            stage = artifact_to_stage.get(artifact.artifact_type.value)
            step = next((item for item in workflow.steps if str(item.stage) == stage), None)
            if step is not None:
                step.status = WorkflowStepStatus.AVAILABLE
                step.output_artifact_version_id = None
                step.completed_at = None
                workflow.current_stage = step.stage
                workflow.status = WorkflowRunStatus.ACTIVE
                workflow.completed_at = None
                for later in workflow.steps:
                    if later.sequence_number > step.sequence_number:
                        later.status = WorkflowStepStatus.LOCKED
        response = ArtifactVersionRead.model_validate(version)
        idem.remember(response.model_dump(mode="json"))
        await self.session.commit()
        return response

    async def get(self, artifact_id: UUID) -> ArtifactRead:
        return self.to_read(await self.get_artifact_model(artifact_id))

    async def list_for_feature(self, feature_id: UUID) -> ArtifactList:
        await FeatureService(self.session).get_model(feature_id)
        artifacts = await self.repository.list_for_feature(feature_id)
        return ArtifactList(items=[self.to_read(item) for item in artifacts], total=len(artifacts))

    async def get_version(self, version_id: UUID) -> ArtifactVersionRead:
        return ArtifactVersionRead.model_validate(await self.get_version_model(version_id))

    async def list_versions(self, artifact_id: UUID) -> ArtifactVersionList:
        await self.get_artifact_model(artifact_id)
        versions = await self.repository.list_versions(artifact_id)
        return ArtifactVersionList(
            items=[ArtifactVersionRead.model_validate(item) for item in versions],
            total=len(versions),
        )

    async def list_dependencies(self, version_id: UUID) -> ArtifactDependencyList:
        await self.get_version_model(version_id)
        dependencies = await self.repository.list_dependencies(version_id)
        return ArtifactDependencyList(
            items=[ArtifactDependencyRead.model_validate(item) for item in dependencies],
            total=len(dependencies),
        )

    async def traceability(self, version_id: UUID) -> TraceabilityRead:
        task_version = await self.get_version_model(version_id)
        task_artifact = await self.get_artifact_model(task_version.artifact_id)
        if task_artifact.artifact_type.value != "TASK_LIST":
            raise DomainError(
                "TRACEABILITY_NOT_AVAILABLE",
                "Traceability is available for Task List versions",
                422,
            )
        plan_version = await self._single_dependency(task_version.id, "Implementation Plan")
        specification_version = await self._single_dependency(plan_version.id, "Specification")
        brief_version = await self._single_dependency(specification_version.id, "Feature Brief")

        brief = brief_version.structured_content_json
        specification = specification_version.structured_content_json
        plan = plan_version.structured_content_json
        tasks = task_version.structured_content_json.get("tasks", [])
        requirements = [
            requirement
            for section in (
                specification.get("functional_requirements", []),
                specification.get("business_rules", []),
                specification.get("non_functional_requirements", []),
            )
            for requirement in section
        ]
        steps = plan.get("steps", [])
        rows: list[TraceabilityRow] = []
        for criterion in brief.get("acceptance_criteria", []):
            criterion_id = str(criterion["id"])
            requirement_ids = sorted(
                str(requirement["id"])
                for requirement in requirements
                if criterion_id in requirement.get("acceptance_criteria_ids", [])
            )
            requirement_set = set(requirement_ids)
            plan_step_ids = sorted(
                str(step["id"])
                for step in steps
                if requirement_set.intersection(step.get("requirement_ids", []))
            )
            plan_step_set = set(plan_step_ids)
            task_ids = sorted(
                str(task["id"])
                for task in tasks
                if requirement_set.intersection(task.get("requirement_ids", []))
                or plan_step_set.intersection(task.get("plan_step_ids", []))
            )
            rows.append(
                TraceabilityRow(
                    acceptance_criterion_id=criterion_id,
                    acceptance_criterion=str(criterion["description"]),
                    requirement_ids=requirement_ids,
                    plan_step_ids=plan_step_ids,
                    task_ids=task_ids,
                )
            )
        return TraceabilityRead(
            brief_version_id=brief_version.id,
            specification_version_id=specification_version.id,
            plan_version_id=plan_version.id,
            task_version_id=task_version.id,
            complete=bool(rows)
            and all(row.requirement_ids and row.plan_step_ids and row.task_ids for row in rows),
            rows=rows,
        )

    async def _single_dependency(self, version_id: UUID, expected_name: str) -> ArtifactVersion:
        dependencies = await self.repository.list_dependencies(version_id)
        if len(dependencies) != 1:
            raise DomainError(
                "TRACEABILITY_INVALID",
                f"{expected_name} dependency chain is incomplete",
                422,
            )
        dependency = await self.repository.get_version(
            dependencies[0].depends_on_artifact_version_id
        )
        if dependency is None:
            raise DomainError(
                "TRACEABILITY_INVALID",
                f"{expected_name} dependency version does not exist",
                422,
            )
        return dependency
