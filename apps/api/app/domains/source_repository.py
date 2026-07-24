from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domains.source_models import Source


class SourceRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, source: Source) -> Source:
        self.session.add(source)
        await self.session.flush()
        await self.session.refresh(source)
        return source

    async def get(self, source_id: UUID) -> Source | None:
        return await self.session.get(Source, source_id)

    async def list_for_feature(self, feature_id: UUID) -> list[Source]:
        result = await self.session.scalars(
            select(Source).where(Source.feature_id == feature_id).order_by(Source.created_at.desc())
        )
        return list(result.all())

    async def delete(self, source: Source) -> None:
        await self.session.delete(source)
