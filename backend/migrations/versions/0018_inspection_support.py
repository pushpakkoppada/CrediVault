"""Department approvals, inspection evidence, custom proofs and account support."""
from alembic import op
import sqlalchemy as sa

revision = "0018_inspection_support"
down_revision = "0017_loan_approval"
branch_labels = None
depends_on = None

hierarchy = ("(code = 'applicant' AND admin_level IS NULL AND reports_to IS NULL) OR "
             "(code <> 'applicant' AND admin_level IS NOT NULL AND admin_level BETWEEN 1 AND 4 AND "
             "((admin_level = 4 AND reports_to IS NULL) OR (admin_level < 4 AND reports_to IS NOT NULL)))")


def upgrade():
    op.drop_constraint("ck_roles_hierarchy", "roles", type_="check")
    op.create_check_constraint("ck_roles_hierarchy", "roles", hierarchy +
        " OR (code = 'admin_department' AND admin_level = 0 AND reports_to = 'district_admin')")
    op.execute("INSERT INTO roles (code,title,admin_level,reports_to) VALUES "
               "('admin_department','Administrative Department',0,'district_admin')")
    for table, col in [("loan_applications", "inspection_officer_id"),
                       ("loan_applications", "inspection_assigned_by"),
                       ("application_documents", "uploaded_by_staff_id")]:
        op.add_column(table, sa.Column(col, sa.Integer(), sa.ForeignKey("staff_accounts.id", ondelete="RESTRICT")))
    op.add_column("loan_applications", sa.Column("inspection_findings", sa.String(2000)))
    op.add_column("loan_applications", sa.Column("inspection_completed_at", sa.DateTime(timezone=True)))
    op.add_column("document_requirement_policies", sa.Column("custom_label", sa.String(100)))
    op.create_table("support_requests",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("workspace", sa.String(12), nullable=False),
        sa.Column("email", sa.String(254), nullable=False),
        sa.Column("message", sa.String(2000), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("closed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("reset_digest", sa.String(64), unique=True),
        sa.Column("expires_at", sa.DateTime(timezone=True)),
        sa.Column("reset_account_id", sa.Integer()))


def downgrade():
    op.execute("DELETE FROM roles WHERE code='admin_department'")
    op.drop_constraint("ck_roles_hierarchy", "roles", type_="check")
    op.create_check_constraint("ck_roles_hierarchy", "roles", hierarchy)
    op.drop_table("support_requests")
    op.drop_column("document_requirement_policies", "custom_label")
    op.drop_column("application_documents", "uploaded_by_staff_id")
    for col in ("inspection_assigned_by", "inspection_officer_id", "inspection_completed_at", "inspection_findings"):
        op.drop_column("loan_applications", col)
