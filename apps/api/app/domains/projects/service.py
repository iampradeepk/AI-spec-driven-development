from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import NotFoundError
from app.domains.projects.models import Project
from app.domains.projects.repository import ProjectRepository
from app.domains.projects.schemas import ProjectCreate, ProjectList, ProjectRead, ProjectUpdate


class ProjectService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repository = ProjectRepository(session)

    async def create(self, data: ProjectCreate, user_id: UUID) -> ProjectRead:
        project = Project(**data.model_dump(), created_by=user_id)
        await self.repository.create(project)
        await self.session.commit()
        return ProjectRead.model_validate(project)

    async def get_model(self, project_id: UUID) -> Project:
        project = await self.repository.get(project_id)
        if project is None:
            raise NotFoundError("Project", project_id)
        return project

    async def get(self, project_id: UUID) -> ProjectRead:
        return ProjectRead.model_validate(await self.get_model(project_id))

    async def list(self) -> ProjectList:
        rows = await self.repository.list()
        items = [
            ProjectRead.model_validate(project).model_copy(update={"feature_count": count})
            for project, count in rows
        ]
        return ProjectList(items=items, total=len(items))

    async def update(self, project_id: UUID, data: ProjectUpdate) -> ProjectRead:
        project = await self.get_model(project_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(project, field, value)
        await self.session.commit()
        await self.session.refresh(project)
        return ProjectRead.model_validate(project)

    async def delete(self, project_id: UUID) -> None:
        project = await self.get_model(project_id)
        await self.repository.delete(project)
        await self.session.commit()
