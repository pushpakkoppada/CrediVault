"""Create and seed the applicant role and four administrative levels."""
from alembic import op
import sqlalchemy as sa

revision = "0001_role_catalog"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    roles = op.create_table(
        "roles",
        sa.Column("code", sa.String(32), primary_key=True),
        sa.Column("title", sa.String(64), nullable=False, unique=True),
        sa.Column("admin_level", sa.SmallInteger(), nullable=True, unique=True),
        sa.Column("reports_to", sa.String(32), sa.ForeignKey("roles.code", ondelete="RESTRICT")),
        sa.CheckConstraint(
            "(code = 'applicant' AND admin_level IS NULL AND reports_to IS NULL) OR "
            "(code <> 'applicant' AND admin_level IS NOT NULL AND admin_level BETWEEN 1 AND 4 AND "
            "((admin_level = 4 AND reports_to IS NULL) OR (admin_level < 4 AND reports_to IS NOT NULL)))",
            name="ck_roles_hierarchy",
        ),
        sa.CheckConstraint("reports_to IS NULL OR reports_to <> code", name="ck_roles_parent"),
    )
    op.bulk_insert(roles, [
        {"code": "applicant", "title": "Applicant", "admin_level": None, "reports_to": None},
        {"code": "main_admin", "title": "Main Administrator", "admin_level": 4, "reports_to": None},
        {"code": "state_admin", "title": "State Administration", "admin_level": 3, "reports_to": "main_admin"},
        {"code": "district_admin", "title": "District Administration", "admin_level": 2, "reports_to": "state_admin"},
        {"code": "field_officer", "title": "Field Officer", "admin_level": 1, "reports_to": "district_admin"},
    ], multiinsert=False)


def downgrade():
    op.drop_table("roles")
