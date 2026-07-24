from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import NotFoundError
from app.domains.feature_models import Feature
from app.domains.feature_repository import FeatureRepository
from app.domains.feature_schemas import FeatureCreate, FeatureList, FeatureRead, FeatureUpdate
from app.domains.projects.service import ProjectService


class FeatureService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repository = FeatureRepository(session)

    async def create(self, project_id: UUID, data: FeatureCreate, user_id: UUID) -> FeatureRead:
        await ProjectService(self.session).get_model(project_id)
        feature = Feature(project_id=project_id, created_by=user_id, **data.model_dump())
        await self.repository.create(feature)
        await self.session.commit()
        return FeatureRead.model_validate(feature)

    async def get_model(self, feature_id: UUID) -> Feature:
        feature = await self.repository.get(feature_id)
        if feature is None:
            raise NotFoundError("Feature", feature_id)
        return feature

    async def get(self, feature_id: UUID) -> FeatureRead:
        return FeatureRead.model_validate(await self.get_model(feature_id))

    async def list_for_project(self, project_id: UUID) -> FeatureList:
        await ProjectService(self.session).get_model(project_id)
        rows = await self.repository.list_for_project(project_id)
        items = [
            FeatureRead.model_validate(feature).model_copy(update={"source_count": count})
            for feature, count in rows
        ]
        return FeatureList(items=items, total=len(items))

    async def update(self, feature_id: UUID, data: FeatureUpdate) -> FeatureRead:
        feature = await self.get_model(feature_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(feature, field, value)
        await self.session.commit()
        await self.session.refresh(feature)
        return FeatureRead.model_validate(feature)

    async def delete(self, feature_id: UUID) -> None:
        feature = await self.get_model(feature_id)
        await self.repository.delete(feature)
        await self.session.commit()
