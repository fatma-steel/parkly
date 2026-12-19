"""Read-only reporting procedure hooks."""

from alembic import op

revision = "0003_procedures"
down_revision = "0002_views"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE OR REPLACE PROCEDURE reporting.sp_refresh_reporting_views()
        LANGUAGE plpgsql AS $$ BEGIN PERFORM 1; END; $$""")
    op.execute("""CREATE OR REPLACE PROCEDURE reporting.sp_refresh_reporting_snapshot()
        LANGUAGE plpgsql AS $$ BEGIN PERFORM 1; END; $$""")


def downgrade() -> None:
    op.execute("DROP PROCEDURE IF EXISTS reporting.sp_refresh_reporting_snapshot()")
    op.execute("DROP PROCEDURE IF EXISTS reporting.sp_refresh_reporting_views()")
