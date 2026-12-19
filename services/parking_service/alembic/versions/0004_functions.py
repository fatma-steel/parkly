"""Parking availability and duration functions."""

from alembic import op

revision = "0004_functions"
down_revision = "0003_procedures"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE OR REPLACE FUNCTION parking.fn_is_spot_available(p_spot_id text, p_start_at timestamptz, p_end_at timestamptz)
        RETURNS boolean AS $$
        SELECT EXISTS (SELECT 1 FROM parking.parking_spots WHERE id = p_spot_id AND status = 'AVAILABLE')
        AND NOT EXISTS (SELECT 1 FROM parking.reservations WHERE spot_id = p_spot_id AND status IN ('PENDING','CONFIRMED') AND start_at < p_end_at AND end_at > p_start_at)
        AND NOT EXISTS (SELECT 1 FROM parking.parking_sessions WHERE spot_id = p_spot_id AND status = 'ACTIVE' AND started_at < p_end_at AND COALESCE(ended_at, 'infinity'::timestamptz) > p_start_at);
        $$ LANGUAGE sql STABLE""")
    op.execute("""CREATE OR REPLACE FUNCTION parking.fn_parking_duration_minutes(p_session_id text)
        RETURNS integer AS $$
        SELECT GREATEST(0, FLOOR(EXTRACT(EPOCH FROM (COALESCE(ended_at, now()) - started_at)) / 60))::integer
        FROM parking.parking_sessions WHERE id = p_session_id;
        $$ LANGUAGE sql STABLE""")


def downgrade() -> None:
    op.execute("DROP FUNCTION IF EXISTS parking.fn_parking_duration_minutes(text)")
    op.execute("DROP FUNCTION IF EXISTS parking.fn_is_spot_available(text,timestamptz,timestamptz)")
