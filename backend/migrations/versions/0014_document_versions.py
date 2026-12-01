"""Track proof versions and document review decisions."""
from alembic import op
import sqlalchemy as sa


revision = "0014_doc_versions"
down_revision = "0013_app_cancel"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "application_documents",
        sa.Column("version_number", sa.Integer(), nullable=False, server_default="1"),
    )
    op.add_column(
        "application_documents",
        sa.Column("supersedes_document_id", sa.String(36), nullable=True),
    )
    op.create_foreign_key(
        "fk_application_documents_supersedes",
        "application_documents", "application_documents",
        ["supersedes_document_id"], ["id"], ondelete="SET NULL",
    )
    op.create_check_constraint(
        "ck_application_document_version", "application_documents", "version_number >= 1",
    )
    op.execute(sa.text("""
        WITH ranked AS (
            SELECT id, ROW_NUMBER() OVER (
                PARTITION BY application_id, document_type
                ORDER BY created_at, id
            ) AS version_number
            FROM application_documents
        )
        UPDATE application_documents AS document
        SET version_number = ranked.version_number
        FROM ranked
        WHERE document.id = ranked.id
    """))
    op.create_index(
        "uq_application_document_version", "application_documents",
        ["application_id", "document_type", "version_number"], unique=True,
    )

    op.create_table(
        "application_document_review_events",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "document_id", sa.String(36),
            sa.ForeignKey("application_documents.id", ondelete="CASCADE"), nullable=False,
        ),
        sa.Column(
            "reviewer_staff_id", sa.Integer(),
            sa.ForeignKey("staff_accounts.id", ondelete="SET NULL"), nullable=True,
        ),
        sa.Column("reviewer_name", sa.String(100), nullable=False),
        sa.Column("reviewer_role", sa.String(64), nullable=False),
        sa.Column("from_status", sa.String(16), nullable=False),
        sa.Column("to_status", sa.String(16), nullable=False),
        sa.Column("note", sa.String(500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(
            "from_status IN ('pending', 'accepted', 'rejected')",
            name="ck_document_review_event_from_status",
        ),
        sa.CheckConstraint(
            "to_status IN ('accepted', 'rejected')",
            name="ck_document_review_event_to_status",
        ),
    )
    op.create_index(
        "ix_document_review_events_document_created",
        "application_document_review_events", ["document_id", "created_at"],
    )


def downgrade():
    op.drop_index(
        "ix_document_review_events_document_created",
        table_name="application_document_review_events",
    )
    op.drop_table("application_document_review_events")
    op.drop_index("uq_application_document_version", table_name="application_documents")
    op.drop_constraint("ck_application_document_version", "application_documents", type_="check")
    op.drop_constraint("fk_application_documents_supersedes", "application_documents", type_="foreignkey")
    op.drop_column("application_documents", "supersedes_document_id")
    op.drop_column("application_documents", "version_number")
