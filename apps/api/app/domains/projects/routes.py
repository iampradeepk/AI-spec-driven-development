from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import CurrentUserId
from app.db.session import get_session
from app.domains.projects.schemas import ProjectCreate, ProjectList, ProjectRead, ProjectUpdate
from app.domains.projects.service import ProjectService

router = APIRouter(prefix="/projects", tags=["projects"])
Session = Annotated[AsyncSession, Depends(get_session)]


@router.post("", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
async def create_project(
    data: ProjectCreate, session: Session, user_id: CurrentUserId
) -> ProjectRead:
    return await ProjectService(session).create(data, user_id)


@router.get("", response_model=ProjectList)
async def list_projects(session: Session) -> ProjectList:
    return await ProjectService(session).list()


@router.get("/{project_id}", response_model=ProjectRead)
async def get_project(project_id: UUID, session: Session) -> ProjectRead:
    return await ProjectService(session).get(project_id)


@router.patch("/{project_id}", response_model=ProjectRead)
async def update_project(project_id: UUID, data: ProjectUpdate, session: Session) -> ProjectRead:
    return await ProjectService(session).update(project_id, data)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(project_id: UUID, session: Session) -> Response:
    await ProjectService(session).delete(project_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
