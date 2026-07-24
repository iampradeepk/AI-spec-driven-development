"""Add immutable artifact lifecycle.

Revision ID: 0003_artifact_lifecycle
Revises: 0002_project_feature_sources
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0003_artifact_lifecycle"
down_revision: str | None = "0002_project_feature_sources"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ARTIFACT_TYPES = (
    "PROJECT_ADD",
    "PROJECT_SDD",
    "FEATURE_BRIEF",
    "FEATURE_ARCHITECTURE",
    "SEQUENCE_DIAGRAM",
    "FLOW_DIAGRAM",
    "SPECIFICATION",
    "IMPLEMENTATION_PLAN",
    "TASK_LIST",
    "TEST_PLAN",
    "SECURITY_REVIEW",
)
VERSION_STATUSES = (
    "DRAFT",
    "REVIEW_PENDING",
    "CHANGES_REQUESTED",
    "APPROVED",
    "REJECTED",
    "SUPERSEDED",
)


def sql_values(values: tuple[str, ...]) -> str:
    return ",".join(f"'{value}'" for value in values)


def upgrade() -> None:
    op.create_table(
        "artifacts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "project_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "feature_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("features.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("artifact_type", sa.String(length=50), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("active_version_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint(
            f"artifact_type IN ({sql_values(ARTIFACT_TYPES)})", name="ck_artifacts_type"
        ),
        sa.UniqueConstraint("feature_id", "artifact_type", name="uq_artifacts_feature_type"),
    )
    op.create_index("ix_artifacts_project_id", "artifacts", ["project_id"])
    op.create_index("ix_artifacts_feature_id", "artifacts", ["feature_id"])

    op.create_table(
        "artifact_versions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "artifact_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("artifacts.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("markdown_content", sa.Text(), nullable=False),
        sa.Column("structured_content_json", postgresql.JSONB(), nullable=False),
        sa.Column("content_hash", sa.String(length=71), nullable=False),
        sa.Column("schema_version", sa.String(length=50), nullable=False),
        sa.Column("renderer_version", sa.String(length=50), nullable=False),
        sa.Column("created_by_type", sa.String(length=20), nullable=False),
        sa.Column("created_by_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint(
            f"status IN ({sql_values(VERSION_STATUSES)})",
            name="ck_artifact_versions_status",
        ),
        sa.CheckConstraint(
            "created_by_type IN ('HUMAN','LLM','SYSTEM')",
            name="ck_artifact_versions_created_by_type",
        ),
        sa.UniqueConstraint("artifact_id", "version_number", name="uq_artifact_versions_number"),
    )
    op.create_index("ix_artifact_versions_artifact_id", "artifact_versions", ["artifact_id"])
    op.create_foreign_key(
        "fk_artifacts_active_version_id",
        "artifacts",
        "artifact_versions",
        ["active_version_id"],
        ["id"],
        ondelete="SET NULL",
    )

    op.create_table(
        "artifact_dependencies",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "artifact_version_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("artifact_versions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "depends_on_artifact_version_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("artifact_versions.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "dependency_type",
            sa.String(length=50),
            server_default="GENERATED_FROM",
            nullable=False,
        ),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint(
            "artifact_version_id <> depends_on_artifact_version_id",
            name="ck_artifact_dependencies_not_self",
        ),
        sa.UniqueConstraint(
            "artifact_version_id",
            "depends_on_artifact_version_id",
            name="uq_artifact_dependencies_pair",
        ),
    )
    op.create_index(
        "ix_artifact_dependencies_version_id",
        "artifact_dependencies",
        ["artifact_version_id"],
    )
    op.create_index(
        "ix_artifact_dependencies_depends_on_id",
        "artifact_dependencies",
        ["depends_on_artifact_version_id"],
    )

    op.execute(
        """
        CREATE FUNCTION prevent_artifact_version_payload_update()
        RETURNS trigger AS $$
        BEGIN
          IF ROW(OLD.artifact_id, OLD.version_number, OLD.markdown_content,
                 OLD.structured_content_json, OLD.content_hash, OLD.schema_version,
                 OLD.renderer_version, OLD.created_by_type, OLD.created_by_id, OLD.created_at)
             IS DISTINCT FROM
             ROW(NEW.artifact_id, NEW.version_number, NEW.markdown_content,
                 NEW.structured_content_json, NEW.content_hash, NEW.schema_version,
                 NEW.renderer_version, NEW.created_by_type, NEW.created_by_id, NEW.created_at)
          THEN
            RAISE EXCEPTION 'artifact version payload is immutable';
          END IF;
          RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
        """
    )
    op.execute(
        """
        CREATE TRIGGER artifact_version_payload_immutable
        BEFORE UPDATE ON artifact_versions
        FOR EACH ROW EXECUTE FUNCTION prevent_artifact_version_payload_update()
        """
    )


def downgrade() -> None:
    op.execute("DROP FUNCTION prevent_artifact_version_payload_update() CASCADE")
    op.drop_table("artifact_dependencies")
    op.drop_constraint("fk_artifacts_active_version_id", "artifacts", type_="foreignkey")
    op.drop_table("artifact_versions")
    op.drop_table("artifacts")
