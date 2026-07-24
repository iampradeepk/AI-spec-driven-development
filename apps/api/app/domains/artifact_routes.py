from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import CurrentUserId
from app.db.session import get_session
from app.domains.artifact_schemas import (
    ArtifactCreate,
    ArtifactDependencyList,
    ArtifactList,
    ArtifactRead,
    ArtifactRevisionCreate,
    ArtifactVersionList,
    ArtifactVersionRead,
    TraceabilityRead,
)
from app.domains.artifact_service import ArtifactService

router = APIRouter(tags=["artifacts"])
Session = Annotated[AsyncSession, Depends(get_session)]


@router.post(
    "/features/{feature_id}/artifacts",
    response_model=ArtifactRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_artifact(
    feature_id: UUID,
    data: ArtifactCreate,
    session: Session,
    user_id: CurrentUserId,
) -> ArtifactRead:
    return await ArtifactService(session).create(feature_id, data, user_id)


@router.get("/features/{feature_id}/artifacts", response_model=ArtifactList)
async def list_artifacts(feature_id: UUID, session: Session) -> ArtifactList:
    return await ArtifactService(session).list_for_feature(feature_id)


@router.get("/artifacts/{artifact_id}", response_model=ArtifactRead)
async def get_artifact(artifact_id: UUID, session: Session) -> ArtifactRead:
    return await ArtifactService(session).get(artifact_id)


@router.get("/artifacts/{artifact_id}/versions", response_model=ArtifactVersionList)
async def list_artifact_versions(artifact_id: UUID, session: Session) -> ArtifactVersionList:
    return await ArtifactService(session).list_versions(artifact_id)


@router.get("/artifact-versions/{version_id}", response_model=ArtifactVersionRead)
async def get_artifact_version(version_id: UUID, session: Session) -> ArtifactVersionRead:
    return await ArtifactService(session).get_version(version_id)


@router.post(
    "/artifact-versions/{version_id}/revisions",
    response_model=ArtifactVersionRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_artifact_revision(
    version_id: UUID,
    data: ArtifactRevisionCreate,
    session: Session,
    user_id: CurrentUserId,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=255)],
) -> ArtifactVersionRead:
    return await ArtifactService(session).create_revision(
        version_id, data, user_id, idempotency_key
    )


@router.get("/artifact-versions/{version_id}/dependencies", response_model=ArtifactDependencyList)
async def list_artifact_dependencies(version_id: UUID, session: Session) -> ArtifactDependencyList:
    return await ArtifactService(session).list_dependencies(version_id)


@router.get("/artifact-versions/{version_id}/traceability", response_model=TraceabilityRead)
async def get_artifact_traceability(version_id: UUID, session: Session) -> TraceabilityRead:
    return await ArtifactService(session).traceability(version_id)
