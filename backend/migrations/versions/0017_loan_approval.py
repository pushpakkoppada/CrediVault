"""Allow an authorized officer to record a loan approval."""
from alembic import op

revision = "0017_loan_approval"
down_revision = "0016_staff_territory"
branch_labels = None
depends_on = None

constraint = "ck_loan_applications_status"
previous = "status IN ('submitted', 'in_review', 'information_requested', 'review_completed', 'cancelled')"


def upgrade():
    op.drop_constraint(constraint, "loan_applications", type_="check")
    op.create_check_constraint(constraint, "loan_applications", previous[:-1] + ", 'approved')")


def downgrade():
    op.execute("UPDATE loan_applications SET status = 'review_completed' WHERE status = 'approved'")
    op.drop_constraint(constraint, "loan_applications", type_="check")
    op.create_check_constraint(constraint, "loan_applications", previous)
