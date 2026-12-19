"""Parking operational views."""

from alembic import op

revision = "0002_views"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE OR REPLACE VIEW parking.vw_available_spots AS
        SELECT s.id, s.lot_id, l.name AS lot_name, s.code, s.floor, s.type, s.status
        FROM parking.parking_spots s JOIN parking.parking_lots l ON l.id = s.lot_id
        WHERE s.status = 'AVAILABLE'""")
    op.execute("""CREATE OR REPLACE VIEW parking.vw_active_parking_sessions AS
        SELECT id, spot_id, vehicle_id, user_id, reservation_id, started_at, ended_at, status
        FROM parking.parking_sessions WHERE status = 'ACTIVE'""")
    op.execute("""CREATE OR REPLACE VIEW parking.vw_daily_parking_revenue AS
        SELECT started_at::date AS business_date, count(*)::integer AS session_count,
               round(coalesce(sum(greatest(extract(epoch FROM (ended_at - started_at)) / 3600, 0) * 50), 0)::numeric, 2) AS estimated_revenue
        FROM parking.parking_sessions WHERE status = 'ENDED' GROUP BY started_at::date""")
    op.execute("""CREATE OR REPLACE VIEW parking.vw_reservation_calendar AS
        SELECT r.id AS reservation_id, r.user_id, r.spot_id, r.start_at, r.end_at, r.status,
               s.code AS spot_code, l.id AS lot_id, l.name AS lot_name
        FROM parking.reservations r JOIN parking.parking_spots s ON s.id = r.spot_id
        JOIN parking.parking_lots l ON l.id = s.lot_id""")
    op.execute("""CREATE OR REPLACE VIEW parking.vw_lot_occupancy AS
        SELECT l.id AS lot_id, l.name, l.capacity, count(s.id)::integer AS spot_count,
               count(s.id) FILTER (WHERE s.status = 'OCCUPIED')::integer AS occupied_count,
               count(s.id) FILTER (WHERE s.status = 'AVAILABLE')::integer AS available_count
        FROM parking.parking_lots l LEFT JOIN parking.parking_spots s ON s.lot_id = l.id
        GROUP BY l.id, l.name, l.capacity""")


def downgrade() -> None:
    for name in ("vw_lot_occupancy", "vw_reservation_calendar", "vw_daily_parking_revenue", "vw_active_parking_sessions", "vw_available_spots"):
        op.execute(f"DROP VIEW IF EXISTS parking.{name}")
