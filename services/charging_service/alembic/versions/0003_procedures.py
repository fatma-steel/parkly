"""Charging session stored procedures."""

from alembic import op

revision = "0003_procedures"
down_revision = "0002_views"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE OR REPLACE PROCEDURE charging.sp_start_charging_session(
        p_charger_id text, p_vehicle_id text, p_user_id text, p_reservation_id text DEFAULT NULL)
        LANGUAGE plpgsql AS $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM charging.chargers WHERE id = p_charger_id AND status = 'AVAILABLE') THEN RAISE EXCEPTION 'charger is not available' USING ERRCODE = '23P01'; END IF;
            INSERT INTO charging.charging_sessions(id, charger_id, vehicle_id, user_id, reservation_id, started_at, kwh_used, status)
            VALUES (gen_random_uuid()::text, p_charger_id, p_vehicle_id, p_user_id, p_reservation_id, clock_timestamp(), 0, 'ACTIVE');
            UPDATE charging.chargers SET status = 'CHARGING' WHERE id = p_charger_id;
        END; $$""")
    op.execute("""CREATE OR REPLACE PROCEDURE charging.sp_end_charging_session(p_session_id text, p_kwh_used numeric)
        LANGUAGE plpgsql AS $$
        DECLARE v_charger_id text; v_reservation_id text;
        BEGIN
            IF p_kwh_used < 0 THEN RAISE EXCEPTION 'kwh_used must be non-negative' USING ERRCODE = '22023'; END IF;
            UPDATE charging.charging_sessions SET ended_at = clock_timestamp(), kwh_used = p_kwh_used, status = 'ENDED'
            WHERE id = p_session_id AND status = 'ACTIVE' RETURNING charger_id, reservation_id INTO v_charger_id, v_reservation_id;
            IF v_charger_id IS NULL THEN RAISE EXCEPTION 'active charging session not found' USING ERRCODE = '02000'; END IF;
            UPDATE charging.chargers SET status = 'AVAILABLE' WHERE id = v_charger_id;
            IF v_reservation_id IS NOT NULL THEN UPDATE charging.reservations SET status = 'COMPLETED' WHERE id = v_reservation_id AND status = 'CONFIRMED'; END IF;
        END; $$""")


def downgrade() -> None:
    op.execute("DROP PROCEDURE IF EXISTS charging.sp_end_charging_session(text,numeric)")
    op.execute("DROP PROCEDURE IF EXISTS charging.sp_start_charging_session(text,text,text,text)")
