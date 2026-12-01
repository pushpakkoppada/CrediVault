"""Record a reviewed application's rejection and the reason given to its applicant."""
import sqlalchemy as sa
from alembic import op

revision = "0020_application_rejection"
down_revision = "0019_application_drafts"
branch_labels = None
depends_on = None


def upgrade():
    op.drop_constraint("ck_loan_applications_status", "loan_applications", type_="check")
    op.create_check_constraint("ck_loan_applications_status", "loan_applications",
        "status IN ('draft', 'submitted', 'in_review', 'information_requested', 'review_completed', 'cancelled', 'approved', 'rejected')")
    op.add_column("loan_application_events", sa.Column("note", sa.String(500)))
    op.add_column("loan_applications", sa.Column("rejection_reason", sa.String(500)))


def downgrade():
    op.execute("UPDATE loan_applications SET status = 'review_completed' WHERE status = 'rejected'")
    op.drop_column("loan_application_events", "note")
    op.drop_column("loan_applications", "rejection_reason")
    op.drop_constraint("ck_loan_applications_status", "loan_applications", type_="check")
    op.create_check_constraint("ck_loan_applications_status", "loan_applications",
        "status IN ('draft', 'submitted', 'in_review', 'information_requested', 'review_completed', 'cancelled', 'approved')")
