"""Add applicant loan submissions and the staff review queue."""
from alembic import op
import sqlalchemy as sa


revision = "0005_loan_applications"
down_revision = "0004_otp_challenges"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "loan_applications",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("applicant_id", sa.Integer(), sa.ForeignKey("applicant_accounts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("loan_category", sa.String(32), nullable=False),
        sa.Column("requested_amount", sa.Integer(), nullable=False),
        sa.Column("tenure_months", sa.SmallInteger(), nullable=False),
        sa.Column("purpose", sa.String(500), nullable=False),
        sa.Column("monthly_income", sa.Integer(), nullable=False),
        sa.Column("employment_type", sa.String(24), nullable=False),
        sa.Column("status", sa.String(32), nullable=False, server_default="submitted"),
        sa.Column("consent_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("loan_category IN ('personal', 'home', 'education', 'vehicle', 'business', 'agriculture', 'medical')", name="ck_loan_applications_category"),
        sa.CheckConstraint("status IN ('submitted', 'in_review', 'information_requested', 'review_completed')", name="ck_loan_applications_status"),
        sa.CheckConstraint("requested_amount BETWEEN 1000 AND 100000000", name="ck_loan_applications_amount"),
        sa.CheckConstraint("tenure_months BETWEEN 1 AND 360", name="ck_loan_applications_tenure"),
        sa.CheckConstraint("monthly_income BETWEEN 0 AND 100000000", name="ck_loan_applications_income"),
        sa.CheckConstraint("employment_type IN ('salaried', 'self_employed', 'agriculture', 'other')", name="ck_loan_applications_employment"),
    )
    op.create_index("ix_loan_applications_status_created", "loan_applications", ["status", "created_at"])
    op.create_index("ix_loan_applications_applicant_created", "loan_applications", ["applicant_id", "created_at"])


def downgrade():
    op.drop_index("ix_loan_applications_applicant_created", table_name="loan_applications")
    op.drop_index("ix_loan_applications_status_created", table_name="loan_applications")
    op.drop_table("loan_applications")
