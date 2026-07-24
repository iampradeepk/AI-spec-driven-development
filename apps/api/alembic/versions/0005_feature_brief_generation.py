"""Add feature brief generation traceability.

Revision ID: 0005_feature_brief_generation
Revises: 0004_governed_workflow
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0005_feature_brief_generation"
down_revision: str | None = "0004_governed_workflow"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "llm_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "workflow_step_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("workflow_steps.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("provider", sa.String(50), nullable=False),
        sa.Column("model", sa.String(100), nullable=False),
        sa.Column("capability", sa.String(80), nullable=False),
        sa.Column("prompt_version", sa.String(80), nullable=False),
        sa.Column("input_tokens", sa.Integer()),
        sa.Column("output_tokens", sa.Integer()),
        sa.Column("estimated_cost", sa.Numeric(14, 6)),
        sa.Column("latency_ms", sa.Integer()),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("error_category", sa.String(30)),
        sa.Column("error_code", sa.String(100)),
        sa.Column("error_message", sa.Text()),
        sa.Column("request_json", postgresql.JSONB(), nullable=False),
        sa.Column("response_json", postgresql.JSONB()),
        sa.Column(
            "started_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("status IN ('RUNNING','SUCCEEDED','FAILED')", name="ck_llm_runs_status"),
        sa.CheckConstraint(
            "error_category IS NULL OR error_category IN "
            "('TIMEOUT','REFUSAL','MALFORMED_OUTPUT','VALIDATION','PROVIDER','NOT_CONFIGURED')",
            name="ck_llm_runs_error_category",
        ),
    )
    op.create_index("ix_llm_runs_workflow_step_id", "llm_runs", ["workflow_step_id"])
    op.add_column("artifact_versions", sa.Column("llm_run_id", postgresql.UUID(as_uuid=True)))
    op.create_foreign_key(
        "fk_artifact_versions_llm_run_id",
        "artifact_versions",
        "llm_runs",
        ["llm_run_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.execute(
        """
        CREATE OR REPLACE FUNCTION prevent_artifact_version_payload_update()
        RETURNS trigger AS $$
        BEGIN
          IF ROW(OLD.artifact_id, OLD.version_number, OLD.markdown_content,
                 OLD.structured_content_json, OLD.content_hash, OLD.schema_version,
                 OLD.renderer_version, OLD.created_by_type, OLD.created_by_id,
                 OLD.llm_run_id, OLD.created_at)
             IS DISTINCT FROM
             ROW(NEW.artifact_id, NEW.version_number, NEW.markdown_content,
                 NEW.structured_content_json, NEW.content_hash, NEW.schema_version,
                 NEW.renderer_version, NEW.created_by_type, NEW.created_by_id,
                 NEW.llm_run_id, NEW.created_at)
          THEN RAISE EXCEPTION 'artifact version payload is immutable'; END IF;
          RETURN NEW;
        END;
        $$ LANGUAGE plpgsql
        """
    )


def downgrade() -> None:
    op.drop_constraint("fk_artifact_versions_llm_run_id", "artifact_versions", type_="foreignkey")
    op.drop_column("artifact_versions", "llm_run_id")
    op.drop_table("llm_runs")
    op.execute(
        """
        CREATE OR REPLACE FUNCTION prevent_artifact_version_payload_update()
        RETURNS trigger AS $$
        BEGIN
          IF ROW(OLD.artifact_id, OLD.version_number, OLD.markdown_content,
                 OLD.structured_content_json, OLD.content_hash, OLD.schema_version,
                 OLD.renderer_version, OLD.created_by_type, OLD.created_by_id, OLD.created_at)
             IS DISTINCT FROM
             ROW(NEW.artifact_id, NEW.version_number, NEW.markdown_content,
                 NEW.structured_content_json, NEW.content_hash, NEW.schema_version,
                 NEW.renderer_version, NEW.created_by_type, NEW.created_by_id, NEW.created_at)
          THEN RAISE EXCEPTION 'artifact version payload is immutable'; END IF;
          RETURN NEW;
        END;
        $$ LANGUAGE plpgsql
        """
    )
