"""Allow Main Administrators to configure document classifications."""
from alembic import op
import sqlalchemy as sa


revision = "0015_doc_policies"
down_revision = "0014_doc_versions"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "document_requirement_policies",
        sa.Column("loan_category", sa.String(32), primary_key=True),
        sa.Column("document_type", sa.String(64), primary_key=True),
        sa.Column("classification", sa.String(16), nullable=False),
        sa.Column("version", sa.SmallInteger(), nullable=False, server_default="1"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column(
            "updated_by_staff_id", sa.Integer(),
            sa.ForeignKey("staff_accounts.id", ondelete="RESTRICT"), nullable=False,
        ),
        sa.CheckConstraint(
            "loan_category IN ('personal', 'home', 'education', 'vehicle', 'business', 'agriculture', 'medical')",
            name="ck_document_requirement_policy_category",
        ),
        sa.CheckConstraint(
            "classification IN ('mandatory', 'conditional', 'optional', 'not_applicable')",
            name="ck_document_requirement_policy_classification",
        ),
    )


def downgrade():
    op.drop_table("document_requirement_policies")
