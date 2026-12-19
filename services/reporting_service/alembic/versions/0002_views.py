"""Read-only reporting views over parking, charging and billing schemas."""

from alembic import op

revision = "0002_views"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE OR REPLACE VIEW reporting.daily_revenue AS
        SELECT revenue_date AS day, session_type, total_revenue AS revenue, currency, payment_count
        FROM billing.vw_daily_revenue""")
    op.execute("""CREATE OR REPLACE VIEW reporting.parking_occupancy AS
        SELECT lot_id, name, capacity, occupied_count AS occupied, available_count AS available,
               CASE WHEN (occupied_count + available_count) = 0 THEN 0
                    ELSE round(occupied_count::numeric / (occupied_count + available_count), 4) END AS occupancy_rate
        FROM parking.vw_lot_occupancy""")
    op.execute("""CREATE OR REPLACE VIEW reporting.charging_usage AS
        SELECT station_id, sum(session_count)::integer AS sessions,
               sum(total_kwh)::numeric(12,3) AS energy_kwh, 0::numeric(12,2) AS revenue
        FROM charging.vw_charger_utilization GROUP BY station_id""")
    op.execute("""CREATE OR REPLACE VIEW reporting.active_sessions AS
        SELECT 'PARKING'::text AS session_type, id, spot_id AS resource_id, vehicle_id, user_id,
               reservation_id, started_at, ended_at, status, NULL::numeric AS kwh_used
        FROM parking.vw_active_parking_sessions
        UNION ALL
        SELECT 'CHARGING'::text, id, charger_id, vehicle_id, user_id, reservation_id,
               started_at, ended_at, status, kwh_used FROM charging.vw_active_charging_sessions""")
    op.execute("""CREATE OR REPLACE VIEW reporting.monthly_summary AS
        SELECT month, payment_count, total_revenue, currency FROM billing.vw_monthly_summary""")


def downgrade() -> None:
    for name in ("monthly_summary", "active_sessions", "charging_usage", "parking_occupancy", "daily_revenue"):
        op.execute(f"DROP VIEW IF EXISTS reporting.{name}")
