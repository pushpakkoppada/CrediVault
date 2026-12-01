"""Store private supporting documents and review metadata."""
from alembic import op
import sqlalchemy as sa


revision = "0007_application_documents"
down_revision = "0006_review_assignment_audit"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "application_documents",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("application_id", sa.String(36), sa.ForeignKey("loan_applications.id", ondelete="CASCADE"), nullable=False),
        sa.Column("storage_key", sa.String(64), nullable=False, unique=True),
        sa.Column("original_filename", sa.String(255), nullable=False),
        sa.Column("content_type", sa.String(64), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("review_status", sa.String(16), nullable=False, server_default="pending"),
        sa.Column("review_note", sa.String(500)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("reviewed_at", sa.DateTime(timezone=True)),
        sa.Column("reviewed_by_staff_id", sa.Integer(), sa.ForeignKey("staff_accounts.id", ondelete="SET NULL")),
        sa.CheckConstraint("review_status IN ('pending', 'accepted', 'rejected')", name="ck_application_document_status"),
        sa.CheckConstraint("size_bytes BETWEEN 1 AND 10485760", name="ck_application_document_size"),
    )
    op.create_index("ix_application_documents_application_created", "application_documents", ["application_id", "created_at"])


def downgrade():
    op.drop_index("ix_application_documents_application_created", table_name="application_documents")
    op.drop_table("application_documents")
