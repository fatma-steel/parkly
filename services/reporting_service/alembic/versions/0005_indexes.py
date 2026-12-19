"""Reporting index boundary.

Reporting is intentionally read-only and owns views rather than tables. Indexes
are created by the parking, charging and billing 0005 revisions on their source
tables; adding an index here would violate the read-only service boundary.
"""

from alembic import op

revision = "0005_indexes"
down_revision = "0004_functions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("COMMENT ON SCHEMA reporting IS 'Read-only views; source-table indexes live in owning services'")


def downgrade() -> None:
    op.execute("COMMENT ON SCHEMA reporting IS NULL")
