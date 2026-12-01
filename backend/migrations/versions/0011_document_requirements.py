"""Add missing document metadata and proof labels."""
from alembic import op
import sqlalchemy as sa


revision = "0011_document_requirements"
down_revision = "0010_remove_otp"
branch_labels = None
depends_on = None


def upgrade():
    # ApplicationDocument already maps updated_at; this creates the DB column
    # required by its list, upload, and review queries on existing installs.
    op.add_column(
        "application_documents",
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.add_column("application_documents", sa.Column("document_type", sa.String(64), nullable=True))


def downgrade():
    op.drop_column("application_documents", "document_type")
    op.drop_column("application_documents", "updated_at")
