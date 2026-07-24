from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domains.feature_models import Feature
from app.domains.projects.models import Project


class ProjectRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, project: Project) -> Project:
        self.session.add(project)
        await self.session.flush()
        await self.session.refresh(project)
        return project

    async def get(self, project_id: UUID) -> Project | None:
        return await self.session.get(Project, project_id)

    async def list(self) -> list[tuple[Project, int]]:
        result = await self.session.execute(
            select(Project, func.count(Feature.id))
            .outerjoin(Feature)
            .group_by(Project.id)
            .order_by(Project.updated_at.desc())
        )
        return [(row[0], int(row[1])) for row in result.all()]

    async def delete(self, project: Project) -> None:
        await self.session.delete(project)
