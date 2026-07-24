from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.domains.source_models import ProcessingStatus, SourceType


class SourceCreate(BaseModel):
    source_type: SourceType
    title: str = Field(min_length=1, max_length=255)
    content: str = Field(min_length=1)
    original_reference: str | None = None

    @model_validator(mode="after")
    def reject_upload_type(self) -> "SourceCreate":
        if self.source_type == SourceType.UPLOADED_FILE:
            raise ValueError("Use the upload endpoint for uploaded files")
        return self


class SourceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    feature_id: UUID
    source_type: SourceType
    title: str
    original_reference: str | None
    extracted_content: str | None
    processing_status: ProcessingStatus
    error_message: str | None
    metadata_json: dict[str, object]
    created_at: datetime
    updated_at: datetime


class SourceList(BaseModel):
    items: list[SourceRead]
    total: int
