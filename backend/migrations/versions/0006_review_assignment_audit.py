"""Add staff assignment and application review audit events."""
from alembic import op
import sqlalchemy as sa


revision = "0006_review_assignment_audit"
down_revision = "0005_loan_applications"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("loan_applications", sa.Column("assigned_staff_id", sa.Integer(), sa.ForeignKey("staff_accounts.id", ondelete="SET NULL"), nullable=True))
    op.add_column("loan_applications", sa.Column("assigned_at", sa.DateTime(timezone=True), nullable=True))
    op.create_table(
        "loan_application_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("application_id", sa.String(36), sa.ForeignKey("loan_applications.id", ondelete="CASCADE"), nullable=False),
        sa.Column("event_type", sa.String(24), nullable=False),
        sa.Column("actor_kind", sa.String(12), nullable=False),
        sa.Column("actor_id", sa.Integer(), nullable=False),
        sa.Column("actor_name", sa.String(100), nullable=False),
        sa.Column("actor_role", sa.String(64), nullable=False),
        sa.Column("from_status", sa.String(32)),
        sa.Column("to_status", sa.String(32)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("event_type IN ('submitted', 'assigned', 'status_changed')", name="ck_loan_application_events_type"),
        sa.CheckConstraint("actor_kind IN ('applicant', 'staff')", name="ck_loan_application_events_actor_kind"),
    )
    op.create_index("ix_loan_application_events_application_created", "loan_application_events", ["application_id", "created_at"])


def downgrade():
    op.drop_index("ix_loan_application_events_application_created", table_name="loan_application_events")
    op.drop_table("loan_application_events")
    op.drop_column("loan_applications", "assigned_at")
    op.drop_column("loan_applications", "assigned_staff_id")
