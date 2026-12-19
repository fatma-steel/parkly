"""Charging operational views."""

from alembic import op

revision = "0002_views"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE OR REPLACE VIEW charging.vw_available_chargers AS
        SELECT c.id, c.station_id, s.name AS station_name, c.code, c.power_kw, c.connector_type, c.status
        FROM charging.chargers c JOIN charging.charging_stations s ON s.id = c.station_id
        WHERE c.status = 'AVAILABLE'""")
    op.execute("""CREATE OR REPLACE VIEW charging.vw_active_charging_sessions AS
        SELECT id, charger_id, vehicle_id, user_id, reservation_id, started_at, ended_at, kwh_used, status
        FROM charging.charging_sessions WHERE status = 'ACTIVE'""")
    op.execute("""CREATE OR REPLACE VIEW charging.vw_daily_charging_usage AS
        SELECT started_at::date AS usage_date, count(*)::integer AS session_count,
               round(coalesce(sum(kwh_used), 0)::numeric, 3) AS total_kwh
        FROM charging.charging_sessions WHERE status = 'ENDED' GROUP BY started_at::date""")
    op.execute("""CREATE OR REPLACE VIEW charging.vw_charger_utilization AS
        SELECT c.id AS charger_id, c.code, c.station_id, c.power_kw,
               count(cs.id)::integer AS session_count,
               coalesce(sum(CASE WHEN cs.ended_at IS NULL THEN 0 ELSE floor(extract(epoch FROM (cs.ended_at-cs.started_at))/60) END), 0)::integer AS active_minutes,
               coalesce(sum(cs.kwh_used), 0)::numeric(12,3) AS total_kwh
        FROM charging.chargers c LEFT JOIN charging.charging_sessions cs ON cs.charger_id = c.id
        GROUP BY c.id, c.code, c.station_id, c.power_kw""")
    op.execute("""CREATE OR REPLACE VIEW charging.vw_station_summary AS
        SELECT s.id AS station_id, s.name, s.address, s.lot_id, count(c.id)::integer AS charger_count,
               count(c.id) FILTER (WHERE c.status = 'AVAILABLE')::integer AS available_count,
               count(c.id) FILTER (WHERE c.status = 'CHARGING')::integer AS charging_count,
               coalesce(sum(c.power_kw), 0)::numeric(12,2) AS total_power_kw
        FROM charging.charging_stations s LEFT JOIN charging.chargers c ON c.station_id = s.id
        GROUP BY s.id, s.name, s.address, s.lot_id""")


def downgrade() -> None:
    for name in ("vw_station_summary", "vw_charger_utilization", "vw_daily_charging_usage", "vw_active_charging_sessions", "vw_available_chargers"):
        op.execute(f"DROP VIEW IF EXISTS charging.{name}")
