from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domains.llm_models import LLMRun
from app.domains.workflow_models import WorkflowStep


class LLMRunRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get(self, run_id: UUID) -> LLMRun | None:
        return await self.session.get(LLMRun, run_id)

    async def list_for_workflow(self, workflow_id: UUID) -> list[LLMRun]:
        result = await self.session.scalars(
            select(LLMRun)
            .join(WorkflowStep, WorkflowStep.id == LLMRun.workflow_step_id)
            .where(WorkflowStep.workflow_run_id == workflow_id)
            .order_by(LLMRun.started_at.desc())
        )
        return list(result.all())
