"""Store geographic assignments for existing staff accounts."""
from alembic import op
import sqlalchemy as sa

revision = "0016_staff_territory"
down_revision = "0015_doc_policies"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("staff_accounts", sa.Column("territory", sa.JSON(), nullable=True))


def downgrade():
    op.drop_column("staff_accounts", "territory")
