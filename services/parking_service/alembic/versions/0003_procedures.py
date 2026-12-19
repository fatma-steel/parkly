"""Parking session stored procedures."""

from alembic import op

revision = "0003_procedures"
down_revision = "0002_views"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE OR REPLACE PROCEDURE parking.sp_start_parking_session(
        p_spot_id text, p_vehicle_id text, p_user_id text, p_reservation_id text DEFAULT NULL)
        LANGUAGE plpgsql AS $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM parking.vehicles WHERE id = p_vehicle_id) THEN RAISE EXCEPTION 'vehicle not found' USING ERRCODE = '23503'; END IF;
            IF NOT EXISTS (SELECT 1 FROM parking.parking_spots WHERE id = p_spot_id AND status = 'AVAILABLE') THEN RAISE EXCEPTION 'spot is not available' USING ERRCODE = '23P01'; END IF;
            INSERT INTO parking.parking_sessions(id, spot_id, vehicle_id, user_id, reservation_id, started_at, status)
            VALUES (gen_random_uuid()::text, p_spot_id, p_vehicle_id, p_user_id, p_reservation_id, clock_timestamp(), 'ACTIVE');
            UPDATE parking.parking_spots SET status = 'OCCUPIED' WHERE id = p_spot_id;
        END; $$""")
    op.execute("""CREATE OR REPLACE PROCEDURE parking.sp_end_parking_session(p_session_id text)
        LANGUAGE plpgsql AS $$
        DECLARE v_spot_id text; v_reservation_id text;
        BEGIN
            UPDATE parking.parking_sessions SET ended_at = clock_timestamp(), status = 'ENDED'
            WHERE id = p_session_id AND status = 'ACTIVE'
            RETURNING spot_id, reservation_id INTO v_spot_id, v_reservation_id;
            IF v_spot_id IS NULL THEN RAISE EXCEPTION 'active session not found' USING ERRCODE = '02000'; END IF;
            UPDATE parking.parking_spots SET status = 'AVAILABLE' WHERE id = v_spot_id;
            IF v_reservation_id IS NOT NULL THEN UPDATE parking.reservations SET status = 'COMPLETED' WHERE id = v_reservation_id AND status = 'CONFIRMED'; END IF;
        END; $$""")


def downgrade() -> None:
    op.execute("DROP PROCEDURE IF EXISTS parking.sp_end_parking_session(text)")
    op.execute("DROP PROCEDURE IF EXISTS parking.sp_start_parking_session(text,text,text,text)")
