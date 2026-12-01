"""Record applicant registrations awaiting verification."""
from alembic import op
import sqlalchemy as sa

revision = "0002_applicant_signup"
down_revision = "0001_role_catalog"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "applicant_accounts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("full_name", sa.String(100), nullable=False),
        sa.Column("email", sa.String(254), nullable=False, unique=True),
        sa.Column("mobile", sa.String(10), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("consent_version", sa.String(32), nullable=False),
        sa.Column("consent_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("role_code", sa.String(32), sa.ForeignKey("roles.code", ondelete="RESTRICT"), nullable=False),
        sa.Column("verified_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("role_code = 'applicant'", name="ck_signup_applicant"),
    )


def downgrade():
    op.drop_table("applicant_accounts")
