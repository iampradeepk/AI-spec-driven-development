from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.domains.artifact_models import Artifact, ArtifactDependency, ArtifactType, ArtifactVersion


class ArtifactRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_artifact(self, artifact: Artifact) -> Artifact:
        self.session.add(artifact)
        await self.session.flush()
        return artifact

    async def create_version(self, version: ArtifactVersion) -> ArtifactVersion:
        self.session.add(version)
        await self.session.flush()
        await self.session.refresh(version)
        return version

    async def get(self, artifact_id: UUID, *, lock: bool = False) -> Artifact | None:
        query = (
            select(Artifact)
            .options(selectinload(Artifact.active_version))
            .where(Artifact.id == artifact_id)
        )
        if lock:
            query = query.with_for_update()
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def get_by_type(self, feature_id: UUID, artifact_type: ArtifactType) -> Artifact | None:
        result = await self.session.execute(
            select(Artifact).where(
                Artifact.feature_id == feature_id, Artifact.artifact_type == artifact_type
            )
        )
        return result.scalar_one_or_none()

    async def list_for_feature(self, feature_id: UUID) -> list[Artifact]:
        result = await self.session.scalars(
            select(Artifact)
            .options(selectinload(Artifact.active_version))
            .where(Artifact.feature_id == feature_id)
            .order_by(Artifact.created_at)
        )
        return list(result.all())

    async def get_version(self, version_id: UUID, *, lock: bool = False) -> ArtifactVersion | None:
        query = select(ArtifactVersion).where(ArtifactVersion.id == version_id)
        if lock:
            query = query.with_for_update()
        return (await self.session.execute(query)).scalar_one_or_none()

    async def get_versions(self, version_ids: list[UUID]) -> list[ArtifactVersion]:
        if not version_ids:
            return []
        result = await self.session.scalars(
            select(ArtifactVersion).where(ArtifactVersion.id.in_(version_ids))
        )
        return list(result.all())

    async def list_versions(self, artifact_id: UUID) -> list[ArtifactVersion]:
        result = await self.session.scalars(
            select(ArtifactVersion)
            .where(ArtifactVersion.artifact_id == artifact_id)
            .order_by(ArtifactVersion.version_number.desc())
        )
        return list(result.all())

    async def list_dependencies(self, version_id: UUID) -> list[ArtifactDependency]:
        result = await self.session.scalars(
            select(ArtifactDependency)
            .where(ArtifactDependency.artifact_version_id == version_id)
            .order_by(ArtifactDependency.created_at)
        )
        return list(result.all())
