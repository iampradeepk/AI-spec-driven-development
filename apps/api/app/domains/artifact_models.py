import uuid
from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING, Any

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.domains.feature_models import Feature
    from app.domains.projects.models import Project


class ArtifactType(StrEnum):
    PROJECT_ADD = "PROJECT_ADD"
    PROJECT_SDD = "PROJECT_SDD"
    FEATURE_BRIEF = "FEATURE_BRIEF"
    FEATURE_ARCHITECTURE = "FEATURE_ARCHITECTURE"
    SEQUENCE_DIAGRAM = "SEQUENCE_DIAGRAM"
    FLOW_DIAGRAM = "FLOW_DIAGRAM"
    SPECIFICATION = "SPECIFICATION"
    IMPLEMENTATION_PLAN = "IMPLEMENTATION_PLAN"
    TASK_LIST = "TASK_LIST"
    TEST_PLAN = "TEST_PLAN"
    SECURITY_REVIEW = "SECURITY_REVIEW"


class ArtifactVersionStatus(StrEnum):
    DRAFT = "DRAFT"
    REVIEW_PENDING = "REVIEW_PENDING"
    CHANGES_REQUESTED = "CHANGES_REQUESTED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    SUPERSEDED = "SUPERSEDED"


class CreatedByType(StrEnum):
    HUMAN = "HUMAN"
    LLM = "LLM"
    SYSTEM = "SYSTEM"


class Artifact(TimestampMixin, Base):
    __tablename__ = "artifacts"
    __table_args__ = (
        UniqueConstraint("feature_id", "artifact_type", name="uq_artifacts_feature_type"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    feature_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("features.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    artifact_type: Mapped[ArtifactType] = mapped_column(
        Enum(ArtifactType, name="artifact_type", native_enum=False), nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    active_version_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "artifact_versions.id",
            name="fk_artifacts_active_version_id",
            ondelete="SET NULL",
            use_alter=True,
        ),
        nullable=True,
    )

    project: Mapped["Project"] = relationship()
    feature: Mapped["Feature"] = relationship()
    versions: Mapped[list["ArtifactVersion"]] = relationship(
        back_populates="artifact",
        cascade="all, delete-orphan",
        foreign_keys="ArtifactVersion.artifact_id",
        order_by="ArtifactVersion.version_number",
    )
    active_version: Mapped["ArtifactVersion | None"] = relationship(
        foreign_keys=[active_version_id], post_update=True
    )


class ArtifactVersion(Base):
    __tablename__ = "artifact_versions"
    __table_args__ = (
        UniqueConstraint("artifact_id", "version_number", name="uq_artifact_versions_number"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    artifact_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("artifacts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[ArtifactVersionStatus] = mapped_column(
        Enum(ArtifactVersionStatus, name="artifact_version_status", native_enum=False),
        nullable=False,
    )
    markdown_content: Mapped[str] = mapped_column(Text, nullable=False)
    structured_content_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    content_hash: Mapped[str] = mapped_column(String(71), nullable=False)
    schema_version: Mapped[str] = mapped_column(String(50), nullable=False)
    renderer_version: Mapped[str] = mapped_column(String(50), nullable=False)
    created_by_type: Mapped[CreatedByType] = mapped_column(
        Enum(CreatedByType, name="artifact_created_by_type", native_enum=False), nullable=False
    )
    created_by_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    llm_run_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("llm_runs.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    artifact: Mapped[Artifact] = relationship(back_populates="versions", foreign_keys=[artifact_id])
    dependencies: Mapped[list["ArtifactDependency"]] = relationship(
        back_populates="artifact_version",
        cascade="all, delete-orphan",
        foreign_keys="ArtifactDependency.artifact_version_id",
    )


class ArtifactDependency(Base):
    __tablename__ = "artifact_dependencies"
    __table_args__ = (
        UniqueConstraint(
            "artifact_version_id",
            "depends_on_artifact_version_id",
            name="uq_artifact_dependencies_pair",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    artifact_version_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("artifact_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    depends_on_artifact_version_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("artifact_versions.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    dependency_type: Mapped[str] = mapped_column(
        String(50), default="GENERATED_FROM", nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    artifact_version: Mapped[ArtifactVersion] = relationship(
        back_populates="dependencies", foreign_keys=[artifact_version_id]
    )
    depends_on_version: Mapped[ArtifactVersion] = relationship(
        foreign_keys=[depends_on_artifact_version_id]
    )
