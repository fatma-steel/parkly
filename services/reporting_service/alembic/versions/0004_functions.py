"""Read-only reporting helper functions."""

from alembic import op

revision = "0004_functions"
down_revision = "0003_procedures"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE OR REPLACE FUNCTION reporting.fn_occupancy_rate(p_occupied integer, p_capacity integer)
        RETURNS numeric AS $$
        SELECT CASE WHEN coalesce(p_capacity, 0) = 0 THEN 0 ELSE round(p_occupied::numeric / p_capacity, 4) END;
        $$ LANGUAGE sql IMMUTABLE""")
    op.execute("""CREATE OR REPLACE FUNCTION reporting.fn_date_range_valid(p_from date, p_to date)
        RETURNS boolean AS $$ SELECT p_from IS NULL OR p_to IS NULL OR p_from <= p_to; $$ LANGUAGE sql IMMUTABLE""")


def downgrade() -> None:
    op.execute("DROP FUNCTION IF EXISTS reporting.fn_date_range_valid(date,date)")
    op.execute("DROP FUNCTION IF EXISTS reporting.fn_occupancy_rate(integer,integer)")
