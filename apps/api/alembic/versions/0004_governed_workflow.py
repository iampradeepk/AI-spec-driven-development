"""Add governed workflow and approvals.

Revision ID: 0004_governed_workflow
Revises: 0003_artifact_lifecycle
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0004_governed_workflow"
down_revision: str | None = "0003_artifact_lifecycle"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TEMPLATE_ID = "10000000-0000-0000-0000-000000000001"


def upgrade() -> None:
    op.create_table(
        "workflow_templates",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False, unique=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )
    op.create_table(
        "workflow_template_steps",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "workflow_template_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("workflow_templates.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("stage", sa.String(30), nullable=False),
        sa.Column("sequence_number", sa.Integer(), nullable=False),
        sa.CheckConstraint(
            "stage IN ('FEATURE_BRIEF','SPECIFICATION','PLAN','TASKS')",
            name="ck_template_step_stage",
        ),
        sa.UniqueConstraint(
            "workflow_template_id", "sequence_number", name="uq_template_step_order"
        ),
        sa.UniqueConstraint("workflow_template_id", "stage", name="uq_template_step_stage"),
    )
    op.create_table(
        "workflow_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "feature_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("features.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "workflow_template_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("workflow_templates.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("current_stage", sa.String(30), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column(
            "started_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.CheckConstraint(
            "current_stage IN ('FEATURE_BRIEF','SPECIFICATION','PLAN','TASKS')",
            name="ck_workflow_run_stage",
        ),
        sa.CheckConstraint(
            "status IN ('ACTIVE','PAUSED','COMPLETED','CANCELLED')", name="ck_workflow_run_status"
        ),
        sa.UniqueConstraint("feature_id", name="uq_workflow_runs_feature"),
    )
    op.create_index("ix_workflow_runs_feature_id", "workflow_runs", ["feature_id"])
    op.create_table(
        "workflow_steps",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "workflow_run_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("workflow_runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("stage", sa.String(30), nullable=False),
        sa.Column("sequence_number", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column(
            "input_artifact_version_ids", postgresql.JSONB(), nullable=False, server_default="[]"
        ),
        sa.Column(
            "output_artifact_version_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("artifact_versions.id", ondelete="SET NULL"),
        ),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("error_message", sa.Text()),
        sa.CheckConstraint(
            "stage IN ('FEATURE_BRIEF','SPECIFICATION','PLAN','TASKS')",
            name="ck_workflow_step_stage",
        ),
        sa.CheckConstraint(
            "status IN ('LOCKED','AVAILABLE','REVIEW_PENDING',"
            "'CHANGES_REQUESTED','REJECTED','COMPLETED')",
            name="ck_workflow_step_status",
        ),
        sa.UniqueConstraint("workflow_run_id", "sequence_number", name="uq_workflow_step_order"),
        sa.UniqueConstraint("workflow_run_id", "stage", name="uq_workflow_step_stage"),
    )
    op.create_index("ix_workflow_steps_workflow_run_id", "workflow_steps", ["workflow_run_id"])
    op.create_table(
        "approval_requests",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "artifact_version_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("artifact_versions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("requested_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "requested_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column("resolved_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("status IN ('PENDING','RESOLVED')", name="ck_approval_request_status"),
        sa.UniqueConstraint("artifact_version_id", name="uq_approval_request_version"),
    )
    op.create_index(
        "ix_approval_requests_artifact_version_id", "approval_requests", ["artifact_version_id"]
    )
    op.create_table(
        "approval_decisions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "approval_request_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("approval_requests.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "artifact_version_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("artifact_versions.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("decision", sa.String(30), nullable=False),
        sa.Column("comments", sa.Text()),
        sa.Column("decided_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("content_hash", sa.String(71), nullable=False),
        sa.Column(
            "decided_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.CheckConstraint(
            "decision IN ('APPROVED','CHANGES_REQUESTED','REJECTED')",
            name="ck_approval_decision_type",
        ),
        sa.UniqueConstraint("approval_request_id", name="uq_approval_decision_request"),
    )
    op.create_index(
        "ix_approval_decisions_artifact_version_id", "approval_decisions", ["artifact_version_id"]
    )
    op.create_table(
        "review_comments",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "artifact_version_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("artifact_versions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("author_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("section_reference", sa.String(255)),
        sa.Column("comment", sa.Text(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column("resolved_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("status IN ('OPEN','RESOLVED')", name="ck_review_comment_status"),
    )
    op.create_index(
        "ix_review_comments_artifact_version_id", "review_comments", ["artifact_version_id"]
    )
    op.create_table(
        "audit_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "feature_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("features.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("actor_id", postgresql.UUID(as_uuid=True)),
        sa.Column("event_type", sa.String(80), nullable=False),
        sa.Column("aggregate_type", sa.String(50), nullable=False),
        sa.Column("aggregate_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("data_json", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )
    op.create_index("ix_audit_events_feature_id", "audit_events", ["feature_id"])
    op.create_table(
        "idempotency_records",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("command_scope", sa.String(255), nullable=False),
        sa.Column("idempotency_key", sa.String(255), nullable=False),
        sa.Column("request_hash", sa.String(71), nullable=False),
        sa.Column("response_json", postgresql.JSONB(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.UniqueConstraint(
            "user_id", "command_scope", "idempotency_key", name="uq_idempotency_command"
        ),
    )

    op.execute(
        "INSERT INTO workflow_templates (id, name, version, active) "
        f"VALUES ('{TEMPLATE_ID}', 'MVP', 1, true)"
    )
    for sequence, stage in enumerate(("FEATURE_BRIEF", "SPECIFICATION", "PLAN", "TASKS"), 1):
        step_id = f"10000000-0000-0000-0000-{sequence:012d}"
        op.execute(
            "INSERT INTO workflow_template_steps "
            "(id, workflow_template_id, stage, sequence_number) "
            f"VALUES ('{step_id}', '{TEMPLATE_ID}', '{stage}', {sequence})"
        )

    op.execute("""
        CREATE FUNCTION prevent_governance_history_mutation() RETURNS trigger AS $$
        BEGIN RAISE EXCEPTION 'governance history is immutable'; END;
        $$ LANGUAGE plpgsql
    """)
    for table in ("approval_decisions", "audit_events"):
        op.execute(f"""
            CREATE TRIGGER {table}_immutable BEFORE UPDATE OR DELETE ON {table}
            FOR EACH ROW EXECUTE FUNCTION prevent_governance_history_mutation()
        """)


def downgrade() -> None:
    op.execute("DROP FUNCTION prevent_governance_history_mutation() CASCADE")
    for table in (
        "idempotency_records",
        "audit_events",
        "review_comments",
        "approval_decisions",
        "approval_requests",
        "workflow_steps",
        "workflow_runs",
        "workflow_template_steps",
        "workflow_templates",
    ):
        op.drop_table(table)
