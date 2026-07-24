from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Response, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.db.session import get_session
from app.domains.source_schemas import SourceCreate, SourceList, SourceRead
from app.domains.source_service import SourceService
from app.domains.source_storage import LocalSourceStorage

router = APIRouter(tags=["sources"])
Session = Annotated[AsyncSession, Depends(get_session)]
ConfiguredSettings = Annotated[Settings, Depends(get_settings)]


def service(session: AsyncSession, settings: Settings) -> SourceService:
    return SourceService(session, LocalSourceStorage(settings.storage_root))


@router.post(
    "/features/{feature_id}/sources", response_model=SourceRead, status_code=status.HTTP_201_CREATED
)
async def create_source(
    feature_id: UUID, data: SourceCreate, session: Session, settings: ConfiguredSettings
) -> SourceRead:
    return await service(session, settings).create_manual(feature_id, data)


@router.post(
    "/features/{feature_id}/sources/uploads",
    response_model=SourceRead,
    status_code=status.HTTP_201_CREATED,
)
async def upload_source(
    feature_id: UUID,
    session: Session,
    settings: ConfiguredSettings,
    title: Annotated[str, Form(min_length=1, max_length=255)],
    file: Annotated[UploadFile, File()],
) -> SourceRead:
    data = await file.read(settings.max_upload_bytes + 1)
    return await service(session, settings).create_upload(
        feature_id,
        title,
        file.filename or "upload",
        file.content_type,
        data,
        settings.max_upload_bytes,
    )


@router.get("/features/{feature_id}/sources", response_model=SourceList)
async def list_sources(
    feature_id: UUID, session: Session, settings: ConfiguredSettings
) -> SourceList:
    return await service(session, settings).list_for_feature(feature_id)


@router.get("/sources/{source_id}", response_model=SourceRead)
async def get_source(source_id: UUID, session: Session, settings: ConfiguredSettings) -> SourceRead:
    return await service(session, settings).get(source_id)


@router.post("/sources/{source_id}/reprocess", response_model=SourceRead)
async def reprocess_source(
    source_id: UUID, session: Session, settings: ConfiguredSettings
) -> SourceRead:
    return await service(session, settings).reprocess(source_id)


@router.delete("/sources/{source_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_source(
    source_id: UUID, session: Session, settings: ConfiguredSettings
) -> Response:
    await service(session, settings).delete(source_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
