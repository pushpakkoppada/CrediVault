"""Remove OTP challenge storage after switching to password-only sign-in."""
from alembic import op
import sqlalchemy as sa

revision = "0010_remove_otp"
down_revision = "0009_assessment_history"
branch_labels = None
depends_on = None


def upgrade():
    op.drop_index("ix_otp_account_purpose_created", table_name="otp_challenges")
    op.drop_table("otp_challenges")


def downgrade():
    op.create_table(
        "otp_challenges",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("account_id", sa.Integer(), sa.ForeignKey("applicant_accounts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("purpose", sa.String(16), nullable=False),
        sa.Column("code_digest", sa.String(64), nullable=False),
        sa.Column("attempts_remaining", sa.SmallInteger(), nullable=False, server_default="5"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("purpose IN ('verify', 'reset')", name="ck_otp_purpose"),
        sa.CheckConstraint("attempts_remaining BETWEEN 0 AND 5", name="ck_otp_attempts"),
    )
    op.create_index("ix_otp_account_purpose_created", "otp_challenges", ["account_id", "purpose", "created_at"])
