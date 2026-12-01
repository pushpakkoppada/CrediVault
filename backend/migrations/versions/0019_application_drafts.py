"""Hold applicant applications as drafts until mandatory proofs are uploaded."""
from alembic import op

revision = "0019_application_drafts"
down_revision = "0018_inspection_support"
branch_labels = None
depends_on = None


def upgrade():
    op.drop_constraint("ck_loan_applications_status", "loan_applications", type_="check")
    op.create_check_constraint("ck_loan_applications_status", "loan_applications",
        "status IN ('draft', 'submitted', 'in_review', 'information_requested', 'review_completed', 'cancelled', 'approved')")


def downgrade():
    op.execute("UPDATE loan_applications SET status = 'cancelled' WHERE status = 'draft'")
    op.drop_constraint("ck_loan_applications_status", "loan_applications", type_="check")
    op.create_check_constraint("ck_loan_applications_status", "loan_applications",
        "status IN ('submitted', 'in_review', 'information_requested', 'review_completed', 'cancelled', 'approved')")
