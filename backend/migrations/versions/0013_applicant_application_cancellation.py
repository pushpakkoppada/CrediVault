"""Allow applicants to cancel their own applications."""
from alembic import op
import sqlalchemy as sa


revision = "0013_app_cancel"
down_revision = "0012_doc_context"
branch_labels = None
depends_on = None


def upgrade():
    op.drop_constraint("ck_loan_applications_status", "loan_applications", type_="check")
    op.create_check_constraint(
        "ck_loan_applications_status", "loan_applications",
        "status IN ('submitted', 'in_review', 'information_requested', 'review_completed', 'cancelled')",
    )


def downgrade():
    bind = op.get_bind()
    cancelled = bind.execute(sa.text("SELECT count(*) FROM loan_applications WHERE status = 'cancelled'")).scalar_one()
    if cancelled:
        raise RuntimeError("Cannot remove applicant cancellation while cancelled applications exist.")
    op.drop_constraint("ck_loan_applications_status", "loan_applications", type_="check")
    op.create_check_constraint(
        "ck_loan_applications_status", "loan_applications",
        "status IN ('submitted', 'in_review', 'information_requested', 'review_completed')",
    )
