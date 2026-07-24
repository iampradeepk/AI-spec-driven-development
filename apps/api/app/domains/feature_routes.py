from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import CurrentUserId
from app.db.session import get_session
from app.domains.feature_schemas import FeatureCreate, FeatureList, FeatureRead, FeatureUpdate
from app.domains.feature_service import FeatureService

router = APIRouter(tags=["features"])
Session = Annotated[AsyncSession, Depends(get_session)]


@router.post(
    "/projects/{project_id}/features",
    response_model=FeatureRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_feature(
    project_id: UUID, data: FeatureCreate, session: Session, user_id: CurrentUserId
) -> FeatureRead:
    return await FeatureService(session).create(project_id, data, user_id)


@router.get("/projects/{project_id}/features", response_model=FeatureList)
async def list_features(project_id: UUID, session: Session) -> FeatureList:
    return await FeatureService(session).list_for_project(project_id)


@router.get("/features/{feature_id}", response_model=FeatureRead)
async def get_feature(feature_id: UUID, session: Session) -> FeatureRead:
    return await FeatureService(session).get(feature_id)


@router.patch("/features/{feature_id}", response_model=FeatureRead)
async def update_feature(feature_id: UUID, data: FeatureUpdate, session: Session) -> FeatureRead:
    return await FeatureService(session).update(feature_id, data)


@router.delete("/features/{feature_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_feature(feature_id: UUID, session: Session) -> Response:
    await FeatureService(session).delete(feature_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
