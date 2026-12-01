"""Store applicant proof links to Google Drive."""
import sqlalchemy as sa
from alembic import op

revision = "0021_document_drive_links"
down_revision = "0020_application_rejection"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("application_documents", sa.Column("drive_url", sa.String(512), nullable=True))


def downgrade():
    op.drop_column("application_documents", "drive_url")
