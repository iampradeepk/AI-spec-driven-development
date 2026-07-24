import uuid
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import Enum, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.domains.projects.models import Project
    from app.domains.source_models import Source


class FeatureStatus(StrEnum):
    DRAFT = "DRAFT"


class Feature(TimestampMixin, Base):
    __tablename__ = "features"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    jira_reference: Mapped[str | None] = mapped_column(String(100))
    owner: Mapped[str | None] = mapped_column(String(200))
    target_release: Mapped[str | None] = mapped_column(String(100))
    status: Mapped[FeatureStatus] = mapped_column(
        Enum(FeatureStatus, name="feature_status", native_enum=False),
        default=FeatureStatus.DRAFT,
        nullable=False,
    )
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)

    project: Mapped["Project"] = relationship(back_populates="features")
    sources: Mapped[list["Source"]] = relationship(
        back_populates="feature", cascade="all, delete-orphan", passive_deletes=True
    )
