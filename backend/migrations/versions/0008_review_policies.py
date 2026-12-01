"""Add versioned, admin-managed review policy thresholds."""
from alembic import op
import sqlalchemy as sa

revision = "0008_review_policies"
down_revision = "0007_application_documents"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "review_policies",
        sa.Column("loan_category", sa.String(32), primary_key=True),
        sa.Column("minimum_monthly_income", sa.Integer(), nullable=False),
        sa.Column("version", sa.SmallInteger(), nullable=False, server_default="1"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_by_staff_id", sa.Integer(), sa.ForeignKey("staff_accounts.id", ondelete="RESTRICT"), nullable=False),
        sa.CheckConstraint("loan_category IN ('personal', 'home', 'education', 'vehicle', 'business', 'agriculture', 'medical')", name="ck_review_policy_category"),
        sa.CheckConstraint("minimum_monthly_income BETWEEN 0 AND 100000000", name="ck_review_policy_income"),
    )


def downgrade():
    op.drop_table("review_policies")
