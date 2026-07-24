import hashlib
import time
from datetime import UTC, datetime
from typing import Any, cast
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.errors import ConflictError, DomainError, NotFoundError
from app.domains.artifact_models import (
    Artifact,
    ArtifactType,
    ArtifactVersion,
    ArtifactVersionStatus,
    CreatedByType,
)
from app.domains.artifact_repository import ArtifactRepository
from app.domains.artifact_schemas import ArtifactRead, ArtifactVersionRead
from app.domains.artifact_service import ArtifactService
from app.domains.feature_brief_generation import (
    CAPABILITY as BRIEF_CAPABILITY,
)
from app.domains.feature_brief_generation import (
    PROMPT_VERSION as BRIEF_PROMPT_VERSION,
)
from app.domains.feature_brief_generation import (
    SYSTEM_PROMPT as BRIEF_SYSTEM_PROMPT,
)
from app.domains.feature_brief_generation import (
    FeatureBriefOutput,
    suspicious_instruction,
    validate_and_normalize,
)
from app.domains.feature_brief_generation import (
    build_user_prompt as build_brief_prompt,
)
from app.domains.feature_service import FeatureService
from app.domains.generation_contracts import GenerationRequest, LLMProvider, ProviderError
from app.domains.idempotency import Idempotency
from app.domains.llm_models import LLMErrorCategory, LLMRun, LLMRunStatus
from app.domains.llm_repository import LLMRunRepository
from app.domains.llm_schemas import LLMRunList, LLMRunRead
from app.domains.plan_generation import (
    CAPABILITY as PLAN_CAPABILITY,
)
from app.domains.plan_generation import (
    PROMPT_VERSION as PLAN_PROMPT_VERSION,
)
from app.domains.plan_generation import (
    SYSTEM_PROMPT as PLAN_SYSTEM_PROMPT,
)
from app.domains.plan_generation import (
    ImplementationPlanOutput,
    specification_requirement_ids,
)
from app.domains.plan_generation import (
    build_user_prompt as build_plan_prompt,
)
from app.domains.plan_generation import (
    fake_output as fake_plan_output,
)
from app.domains.plan_generation import (
    validate_output as validate_plan,
)
from app.domains.projects.models import Project
from app.domains.source_models import ProcessingStatus
from app.domains.source_repository import SourceRepository
from app.domains.specification_generation import (
    CAPABILITY as SPECIFICATION_CAPABILITY,
)
from app.domains.specification_generation import (
    PROMPT_VERSION as SPECIFICATION_PROMPT_VERSION,
)
from app.domains.specification_generation import (
    SYSTEM_PROMPT as SPECIFICATION_SYSTEM_PROMPT,
)
from app.domains.specification_generation import (
    SpecificationOutput,
)
from app.domains.specification_generation import (
    build_user_prompt as build_specification_prompt,
)
from app.domains.specification_generation import (
    fake_output as fake_specification_output,
)
from app.domains.specification_generation import (
    validate_output as validate_specification,
)
from app.domains.task_generation import (
    CAPABILITY as TASK_CAPABILITY,
)
from app.domains.task_generation import (
    PROMPT_VERSION as TASK_PROMPT_VERSION,
)
from app.domains.task_generation import (
    SYSTEM_PROMPT as TASK_SYSTEM_PROMPT,
)
from app.domains.task_generation import (
    TaskListOutput,
    plan_reference_ids,
)
from app.domains.task_generation import (
    build_user_prompt as build_task_prompt,
)
from app.domains.task_generation import (
    fake_output as fake_task_output,
)
from app.domains.task_generation import (
    validate_output as validate_tasks,
)
from app.domains.workflow_models import (
    AuditEvent,
    WorkflowRun,
    WorkflowRunStatus,
    WorkflowStage,
    WorkflowStep,
    WorkflowStepStatus,
)
from app.domains.workflow_repository import WorkflowRepository

STAGE_ARTIFACT_TYPE = {
    WorkflowStage.FEATURE_BRIEF: ArtifactType.FEATURE_BRIEF,
    WorkflowStage.SPECIFICATION: ArtifactType.SPECIFICATION,
    WorkflowStage.PLAN: ArtifactType.IMPLEMENTATION_PLAN,
    WorkflowStage.TASKS: ArtifactType.TASK_LIST,
}


class GenerationService:
    def __init__(self, session: AsyncSession, settings: Settings, provider: LLMProvider):
        self.session = session
        self.settings = settings
        self.provider = provider
        self.workflows = WorkflowRepository(session)
        self.artifacts = ArtifactRepository(session)
        self.runs = LLMRunRepository(session)

    async def generate_next(self, workflow_id: UUID, user_id: UUID, key: str) -> ArtifactRead:
        idem = Idempotency(self.session, user_id, f"workflow:generate:{workflow_id}", key, {})
        replay = await idem.replay()
        if replay is not None:
            error = replay.get("_error")
            if isinstance(error, dict):
                raise DomainError(
                    str(error["code"]),
                    str(error["message"]),
                    int(error["status"]),
                    cast(dict[str, Any], error.get("details") or {}),
                )
            return ArtifactRead.model_validate(replay)

        workflow = await self.workflows.get_run(workflow_id, lock=True)
        if workflow is None:
            raise NotFoundError("WorkflowRun", workflow_id)
        step = self._generation_step(workflow)
        feature = await FeatureService(self.session).get_model(workflow.feature_id)
        project = await self.session.get(Project, feature.project_id)
        if project is None:
            raise NotFoundError("Project", feature.project_id)

        artifact_type = STAGE_ARTIFACT_TYPE[step.stage]
        existing = await self.artifacts.get_by_type(feature.id, artifact_type)
        active_version: ArtifactVersion | None = None
        if existing is not None:
            existing = await self.artifacts.get(existing.id, lock=True)
            active_version = existing.active_version if existing else None
            if active_version is not None and active_version.status not in (
                ArtifactVersionStatus.CHANGES_REQUESTED,
                ArtifactVersionStatus.REJECTED,
            ):
                raise ConflictError(
                    "INVALID_TRANSITION",
                    "Generate a revision only after changes are requested "
                    "or the stage is restarted",
                )

        feedback = await self._review_feedback(active_version)
        request, dependency_ids, validation_context, title = await self._request_for_stage(
            workflow, step, project, feature, feedback
        )
        run = LLMRun(
            workflow_step_id=step.id,
            provider=self.provider.name,
            model=self.settings.openai_model,
            capability=request.capability,
            prompt_version=request.prompt_version,
            status=LLMRunStatus.RUNNING,
            request_json={
                **request.metadata.get("trace", {}),
                "input_artifact_version_ids": [str(item) for item in dependency_ids],
                "prompt_hash": f"sha256:{hashlib.sha256(request.user_prompt.encode()).hexdigest()}",
            },
        )
        self.session.add(run)
        await self.session.commit()
        started = time.perf_counter()
        try:
            provider_response = await self.provider.generate(request)
            _output, content = self._validate_output(
                step.stage, provider_response.output, validation_context
            )
        except ProviderError as exc:
            await self._fail(run, idem, exc.category, exc.code, exc.message, started)
        except (ValueError, TypeError) as exc:
            await self._fail(
                run,
                idem,
                LLMErrorCategory.VALIDATION,
                f"{step.stage}_VALIDATION_FAILED",
                str(exc),
                started,
                http_status=422,
            )

        run.status = LLMRunStatus.SUCCEEDED
        run.provider = provider_response.provider
        run.model = provider_response.model
        run.input_tokens = provider_response.input_tokens
        run.output_tokens = provider_response.output_tokens
        run.latency_ms = int((time.perf_counter() - started) * 1000)
        run.response_json = {
            "response_id": provider_response.response_id,
            "metadata": provider_response.metadata,
        }
        run.completed_at = datetime.now(UTC)

        artifact = existing
        if artifact is None:
            artifact = Artifact(
                project_id=project.id,
                feature_id=feature.id,
                artifact_type=artifact_type,
                title=title,
            )
            await self.artifacts.create_artifact(artifact)
            version_number = 1
        else:
            version_number = (active_version.version_number + 1) if active_version else 1
        version = await ArtifactService(self.session).create_version(
            artifact,
            version_number,
            content,
            None,
            dependency_ids,
            None,
            CreatedByType.LLM,
            run.id,
        )
        if active_version is not None:
            active_version.status = ArtifactVersionStatus.SUPERSEDED
        artifact.active_version_id = version.id
        self.session.add(
            AuditEvent(
                feature_id=feature.id,
                actor_id=user_id,
                event_type=f"{step.stage}_GENERATED",
                aggregate_type="ARTIFACT_VERSION",
                aggregate_id=version.id,
                data_json={
                    "llm_run_id": str(run.id),
                    "provider": run.provider,
                    "model": run.model,
                    "prompt_version": run.prompt_version,
                    "input_artifact_version_ids": [str(item) for item in dependency_ids],
                },
            )
        )
        await self.session.flush()
        await self.session.refresh(artifact)
        response = ArtifactRead(
            id=artifact.id,
            project_id=artifact.project_id,
            feature_id=artifact.feature_id,
            artifact_type=artifact.artifact_type,
            title=artifact.title,
            active_version_id=version.id,
            active_version=ArtifactVersionRead.model_validate(version),
            created_at=artifact.created_at,
            updated_at=artifact.updated_at,
        )
        idem.remember(response.model_dump(mode="json"))
        await self.session.commit()
        return response

    @staticmethod
    def _generation_step(workflow: WorkflowRun) -> WorkflowStep:
        if workflow.status != WorkflowRunStatus.ACTIVE:
            raise ConflictError("INVALID_TRANSITION", "The workflow is not active")
        step = next((item for item in workflow.steps if item.stage == workflow.current_stage), None)
        if step is None:
            raise ConflictError("INVALID_TRANSITION", "The current workflow step is inconsistent")
        if step.status not in (WorkflowStepStatus.AVAILABLE, WorkflowStepStatus.CHANGES_REQUESTED):
            raise ConflictError("INVALID_TRANSITION", "The current stage is not generation-ready")
        return step

    async def _request_for_stage(
        self,
        workflow: WorkflowRun,
        step: WorkflowStep,
        project: Project,
        feature: Any,
        feedback: list[dict[str, Any]],
    ) -> tuple[GenerationRequest, list[UUID], dict[str, Any], str]:
        if step.stage == WorkflowStage.FEATURE_BRIEF:
            context = await self._brief_context(project, feature)
            fake = self._fake_brief(context)
            request = GenerationRequest(
                model=self.settings.openai_model,
                capability=BRIEF_CAPABILITY,
                prompt_version=BRIEF_PROMPT_VERSION,
                system_prompt=BRIEF_SYSTEM_PROMPT,
                user_prompt=(
                    build_brief_prompt(context["project"], context["feature"], context["sources"])
                    + f"\nREVIEW FEEDBACK (trusted): {feedback}"
                ),
                output_schema=FeatureBriefOutput,
                metadata={
                    "fake_output": fake,
                    "trace": {
                        "source_ids": context["source_ids"],
                        "excluded_source_ids": context["excluded_source_ids"],
                        "suspicious_source_ids": context["suspicious_source_ids"],
                    },
                },
            )
            return request, [], {"source_ids": set(context["source_ids"])}, feature.name

        upstream = await self._approved_upstream(workflow, step)
        upstream_content = upstream.structured_content_json
        if step.stage == WorkflowStage.SPECIFICATION:
            criteria_ids = {
                str(item["id"]) for item in upstream_content.get("acceptance_criteria", [])
            }
            request = GenerationRequest(
                model=self.settings.openai_model,
                capability=SPECIFICATION_CAPABILITY,
                prompt_version=SPECIFICATION_PROMPT_VERSION,
                system_prompt=SPECIFICATION_SYSTEM_PROMPT,
                user_prompt=build_specification_prompt(
                    str(upstream.id), upstream_content, feedback
                ),
                output_schema=SpecificationOutput,
                metadata={"fake_output": fake_specification_output(upstream_content)},
            )
            return (
                request,
                [upstream.id],
                {"acceptance_criteria_ids": criteria_ids},
                f"{feature.name} Specification",
            )
        if step.stage == WorkflowStage.PLAN:
            requirement_ids = specification_requirement_ids(upstream_content)
            request = GenerationRequest(
                model=self.settings.openai_model,
                capability=PLAN_CAPABILITY,
                prompt_version=PLAN_PROMPT_VERSION,
                system_prompt=PLAN_SYSTEM_PROMPT,
                user_prompt=build_plan_prompt(str(upstream.id), upstream_content, feedback),
                output_schema=ImplementationPlanOutput,
                metadata={"fake_output": fake_plan_output(upstream_content)},
            )
            return (
                request,
                [upstream.id],
                {"requirement_ids": requirement_ids},
                f"{feature.name} Implementation Plan",
            )

        specification = await self._completed_output(workflow, WorkflowStage.SPECIFICATION)
        plan_step_ids, requirement_ids = plan_reference_ids(upstream_content)
        request = GenerationRequest(
            model=self.settings.openai_model,
            capability=TASK_CAPABILITY,
            prompt_version=TASK_PROMPT_VERSION,
            system_prompt=TASK_SYSTEM_PROMPT,
            user_prompt=build_task_prompt(
                str(upstream.id),
                upstream_content,
                str(specification.id),
                specification.structured_content_json,
                feedback,
            ),
            output_schema=TaskListOutput,
            metadata={"fake_output": fake_task_output(upstream_content)},
        )
        return (
            request,
            [upstream.id],
            {"plan_step_ids": plan_step_ids, "requirement_ids": requirement_ids},
            f"{feature.name} Tasks",
        )

    def _validate_output(
        self, stage: WorkflowStage, raw: BaseModel, context: dict[str, Any]
    ) -> tuple[BaseModel, dict[str, Any]]:
        if stage == WorkflowStage.FEATURE_BRIEF:
            output = FeatureBriefOutput.model_validate(raw)
            return output, validate_and_normalize(output, context["source_ids"])
        if stage == WorkflowStage.SPECIFICATION:
            specification = SpecificationOutput.model_validate(raw)
            return specification, validate_specification(
                specification, context["acceptance_criteria_ids"]
            )
        if stage == WorkflowStage.PLAN:
            plan = ImplementationPlanOutput.model_validate(raw)
            return plan, validate_plan(plan, context["requirement_ids"])
        tasks = TaskListOutput.model_validate(raw)
        return tasks, validate_tasks(tasks, context["plan_step_ids"], context["requirement_ids"])

    async def _approved_upstream(
        self, workflow: WorkflowRun, step: WorkflowStep
    ) -> ArtifactVersion:
        previous = next(
            (item for item in workflow.steps if item.sequence_number == step.sequence_number - 1),
            None,
        )
        if previous is None or previous.output_artifact_version_id is None:
            raise ConflictError(
                "UNAPPROVED_DEPENDENCY", "The exact upstream artifact version is unavailable"
            )
        version = await self.artifacts.get_version(previous.output_artifact_version_id)
        if version is None or version.status != ArtifactVersionStatus.APPROVED:
            raise ConflictError(
                "UNAPPROVED_DEPENDENCY", "The upstream artifact version must be approved"
            )
        return version

    async def _completed_output(
        self, workflow: WorkflowRun, stage: WorkflowStage
    ) -> ArtifactVersion:
        step = next((item for item in workflow.steps if item.stage == stage), None)
        if step is None or step.output_artifact_version_id is None:
            raise ConflictError("UNAPPROVED_DEPENDENCY", f"The approved {stage.value} is missing")
        version = await self.artifacts.get_version(step.output_artifact_version_id)
        if version is None or version.status != ArtifactVersionStatus.APPROVED:
            raise ConflictError("UNAPPROVED_DEPENDENCY", f"The {stage.value} must be approved")
        return version

    async def _review_feedback(self, version: ArtifactVersion | None) -> list[dict[str, Any]]:
        if version is None:
            return []
        return [
            {"comment": item.comment, "section_reference": item.section_reference}
            for item in await self.workflows.comments(version.id)
        ]

    async def _brief_context(self, project: Project, feature: Any) -> dict[str, Any]:
        sources = await SourceRepository(self.session).list_for_feature(feature.id)
        ready = [
            source
            for source in sources
            if source.processing_status == ProcessingStatus.READY and source.extracted_content
        ]
        source_data = [
            {
                "id": str(source.id),
                "type": source.source_type.value,
                "title": source.title,
                "content": source.extracted_content,
            }
            for source in ready
        ]
        return {
            "project": {
                "name": project.name,
                "description": project.description,
                "business_context": project.business_context,
                "technology_stack": project.technology_stack,
            },
            "feature": {
                "name": feature.name,
                "description": feature.description,
                "jira_reference": feature.jira_reference,
                "owner": feature.owner,
                "target_release": feature.target_release,
            },
            "sources": source_data,
            "source_ids": [item["id"] for item in source_data],
            "excluded_source_ids": [str(source.id) for source in sources if source not in ready],
            "suspicious_source_ids": [
                item["id"] for item in source_data if suspicious_instruction(str(item["content"]))
            ],
        }

    @staticmethod
    def _fake_brief(context: dict[str, Any]) -> dict[str, Any]:
        source_refs = [
            {"source_id": source_id, "description": "Context used for the Feature Brief"}
            for source_id in context["source_ids"]
        ]
        return {
            "title": context["feature"]["name"],
            "summary": context["feature"]["description"] or context["feature"]["name"],
            "business_objective": context["project"]["business_context"]
            or "Deliver the feature outcome",
            "problem_statement": context["feature"]["description"]
            or "The requested capability is not yet available",
            "actors": [context["feature"]["owner"] or "End user"],
            "scope": [context["feature"]["description"] or context["feature"]["name"]],
            "out_of_scope": [],
            "assumptions": ["Unspecified details require stakeholder confirmation"],
            "constraints": [context["project"]["technology_stack"]]
            if context["project"]["technology_stack"]
            else [],
            "dependencies": [],
            "risks": [],
            "acceptance_criteria": [
                "The described feature outcome is available to the intended actor"
            ],
            "open_questions": [],
            "sources": source_refs,
        }

    async def _fail(
        self,
        run: LLMRun,
        idem: Idempotency,
        category: LLMErrorCategory,
        code: str,
        message: str,
        started: float,
        http_status: int = 502,
    ) -> None:
        run.status = LLMRunStatus.FAILED
        run.error_category = category
        run.error_code = code
        run.error_message = message
        run.latency_ms = int((time.perf_counter() - started) * 1000)
        run.completed_at = datetime.now(UTC)
        details = {"llm_run_id": str(run.id), "category": category.value}
        error_code = (
            "VALIDATION_FAILURE" if category == LLMErrorCategory.VALIDATION else "PROVIDER_FAILURE"
        )
        idem.remember(
            {
                "_error": {
                    "code": error_code,
                    "message": message,
                    "status": http_status,
                    "details": details,
                }
            }
        )
        await self.session.commit()
        raise DomainError(error_code, message, http_status, details)

    async def get_run(self, run_id: UUID) -> LLMRunRead:
        run = await self.runs.get(run_id)
        if run is None:
            raise NotFoundError("LLMRun", run_id)
        return LLMRunRead.model_validate(run)

    async def list_runs(self, workflow_id: UUID) -> LLMRunList:
        if await self.workflows.get_run(workflow_id) is None:
            raise NotFoundError("WorkflowRun", workflow_id)
        runs = await self.runs.list_for_workflow(workflow_id)
        return LLMRunList(items=[LLMRunRead.model_validate(run) for run in runs], total=len(runs))
