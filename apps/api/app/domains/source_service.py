import asyncio
from io import BytesIO
from pathlib import Path
from uuid import UUID

from fastapi import status
from pypdf import PdfReader
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import DomainError, NotFoundError
from app.domains.feature_service import FeatureService
from app.domains.source_models import ProcessingStatus, Source, SourceType
from app.domains.source_repository import SourceRepository
from app.domains.source_schemas import SourceCreate, SourceList, SourceRead
from app.domains.source_storage import SourceStorage

ALLOWED_SUFFIXES = {".txt", ".md", ".pdf"}


def extract_content(filename: str, data: bytes) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix in {".txt", ".md"}:
        return data.decode("utf-8")
    if suffix == ".pdf":
        reader = PdfReader(BytesIO(data))
        content = "\n\n".join(page.extract_text() or "" for page in reader.pages).strip()
        if not content:
            raise ValueError("The PDF contains no extractable text")
        return content
    raise ValueError("Unsupported file type")


class SourceService:
    def __init__(self, session: AsyncSession, storage: SourceStorage):
        self.session = session
        self.repository = SourceRepository(session)
        self.storage = storage

    async def get_model(self, source_id: UUID) -> Source:
        source = await self.repository.get(source_id)
        if source is None:
            raise NotFoundError("Source", source_id)
        return source

    async def create_manual(self, feature_id: UUID, data: SourceCreate) -> SourceRead:
        feature = await FeatureService(self.session).get_model(feature_id)
        source = Source(
            project_id=feature.project_id,
            feature_id=feature.id,
            source_type=data.source_type,
            title=data.title,
            original_reference=data.original_reference,
            extracted_content=data.content,
            processing_status=ProcessingStatus.READY,
            metadata_json={},
        )
        await self.repository.create(source)
        await self.session.commit()
        return SourceRead.model_validate(source)

    async def create_upload(
        self,
        feature_id: UUID,
        title: str,
        filename: str,
        content_type: str | None,
        data: bytes,
        max_bytes: int,
    ) -> SourceRead:
        suffix = Path(filename).suffix.lower()
        if suffix not in ALLOWED_SUFFIXES:
            raise DomainError(
                "UNSUPPORTED_UPLOAD",
                "Only .txt, .md, and text-based .pdf files are supported",
                status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            )
        if len(data) > max_bytes:
            raise DomainError(
                "UPLOAD_TOO_LARGE",
                f"Upload exceeds the {max_bytes}-byte limit",
                status.HTTP_413_CONTENT_TOO_LARGE,
            )
        feature = await FeatureService(self.session).get_model(feature_id)
        source = Source(
            project_id=feature.project_id,
            feature_id=feature.id,
            source_type=SourceType.UPLOADED_FILE,
            title=title,
            original_reference=filename,
            processing_status=ProcessingStatus.PROCESSING,
            metadata_json={"filename": filename, "content_type": content_type, "size": len(data)},
        )
        await self.repository.create(source)
        storage_key = await self.storage.save(feature.id, source.id, filename, data)
        source.metadata_json = {**source.metadata_json, "storage_key": storage_key}
        try:
            source.extracted_content = await asyncio.to_thread(extract_content, filename, data)
            source.processing_status = ProcessingStatus.READY
        except (UnicodeDecodeError, ValueError, OSError) as exc:
            source.processing_status = ProcessingStatus.FAILED
            source.error_message = str(exc)
        await self.session.commit()
        await self.session.refresh(source)
        return SourceRead.model_validate(source)

    async def get(self, source_id: UUID) -> SourceRead:
        return SourceRead.model_validate(await self.get_model(source_id))

    async def list_for_feature(self, feature_id: UUID) -> SourceList:
        await FeatureService(self.session).get_model(feature_id)
        sources = await self.repository.list_for_feature(feature_id)
        return SourceList(
            items=[SourceRead.model_validate(item) for item in sources], total=len(sources)
        )

    async def reprocess(self, source_id: UUID) -> SourceRead:
        source = await self.get_model(source_id)
        if source.source_type != SourceType.UPLOADED_FILE:
            source.processing_status = ProcessingStatus.READY
            source.error_message = None
        else:
            storage_key = str(source.metadata_json["storage_key"])
            data = await self.storage.read(storage_key)
            source.processing_status = ProcessingStatus.PROCESSING
            try:
                source.extracted_content = await asyncio.to_thread(
                    extract_content, source.original_reference or source.title, data
                )
                source.processing_status = ProcessingStatus.READY
                source.error_message = None
            except (UnicodeDecodeError, ValueError, OSError) as exc:
                source.processing_status = ProcessingStatus.FAILED
                source.error_message = str(exc)
        await self.session.commit()
        await self.session.refresh(source)
        return SourceRead.model_validate(source)

    async def delete(self, source_id: UUID) -> None:
        source = await self.get_model(source_id)
        await self.repository.delete(source)
        await self.session.commit()
