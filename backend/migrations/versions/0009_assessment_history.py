"""Persist explainable assessment snapshots and rule-set versions."""
from alembic import op
import sqlalchemy as sa

revision = "0009_assessment_history"
down_revision = "0008_review_policies"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "eligibility_assessments",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("application_id", sa.String(36), sa.ForeignKey("loan_applications.id", ondelete="CASCADE"), nullable=False),
        sa.Column("rule_set_version", sa.String(100), nullable=False),
        sa.Column("result", sa.String(100), nullable=False),
        sa.Column("checks", sa.JSON(), nullable=False),
        sa.Column("assessed_by_staff_id", sa.Integer(), sa.ForeignKey("staff_accounts.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("assessed_by_name", sa.String(100), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_assessment_application_created", "eligibility_assessments", ["application_id", "created_at"])


def downgrade():
    op.drop_index("ix_assessment_application_created", table_name="eligibility_assessments")
    op.drop_table("eligibility_assessments")
