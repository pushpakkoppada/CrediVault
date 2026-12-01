"""Store applicant circumstances used by dynamic document rules."""
from alembic import op
import sqlalchemy as sa


revision = "0012_doc_context"
down_revision = "0011_document_requirements"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("loan_applications", sa.Column("document_context", sa.JSON(), nullable=True))
    op.execute("UPDATE loan_applications SET document_context = '{}' WHERE document_context IS NULL")
    op.alter_column("loan_applications", "document_context", nullable=False, server_default="{}")


def downgrade():
    op.drop_column("loan_applications", "document_context")
