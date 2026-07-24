from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domains.feature_models import Feature
from app.domains.source_models import Source


class FeatureRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, feature: Feature) -> Feature:
        self.session.add(feature)
        await self.session.flush()
        await self.session.refresh(feature)
        return feature

    async def get(self, feature_id: UUID) -> Feature | None:
        return await self.session.get(Feature, feature_id)

    async def list_for_project(self, project_id: UUID) -> list[tuple[Feature, int]]:
        result = await self.session.execute(
            select(Feature, func.count(Source.id))
            .outerjoin(Source)
            .where(Feature.project_id == project_id)
            .group_by(Feature.id)
            .order_by(Feature.updated_at.desc())
        )
        return [(row[0], int(row[1])) for row in result.all()]

    async def delete(self, feature: Feature) -> None:
        await self.session.delete(feature)
