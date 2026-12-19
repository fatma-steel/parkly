"""Parking tables, foreign keys and overlap constraints."""

from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS parking")
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")
    op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")
    op.create_table(
        "vehicles",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("plate", sa.String(30), nullable=False),
        sa.Column("owner_id", sa.String(36), nullable=False),
        sa.Column("type", sa.String(30), nullable=False),
        sa.UniqueConstraint("plate", name="uq_parking_vehicles_plate"), schema="parking")
    op.create_table(
        "parking_lots",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("address", sa.String(300), nullable=False),
        sa.Column("capacity", sa.Integer, nullable=False),
        sa.CheckConstraint("capacity > 0", name="ck_parking_lots_capacity"), schema="parking")
    op.create_table(
        "parking_spots",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("lot_id", sa.String(36), nullable=False),
        sa.Column("code", sa.String(50), nullable=False),
        sa.Column("floor", sa.Integer, nullable=False, server_default="0"),
        sa.Column("type", sa.String(30), nullable=False, server_default="STANDARD"),
        sa.Column("status", sa.String(30), nullable=False, server_default="AVAILABLE"),
        sa.ForeignKeyConstraint(["lot_id"], ["parking.parking_lots.id"], ondelete="CASCADE", name="fk_parking_spots_lot"),
        sa.UniqueConstraint("lot_id", "code", name="uq_parking_spots_lot_code"),
        sa.CheckConstraint("status IN ('AVAILABLE','OCCUPIED','OUT_OF_SERVICE')", name="ck_parking_spots_status"), schema="parking")
    op.create_table(
        "reservations",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("user_id", sa.String(36), nullable=False),
        sa.Column("spot_id", sa.String(36), nullable=False),
        sa.Column("start_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(30), nullable=False, server_default="CONFIRMED"),
        sa.ForeignKeyConstraint(["spot_id"], ["parking.parking_spots.id"], ondelete="CASCADE", name="fk_parking_reservations_spot"),
        sa.CheckConstraint("end_at > start_at", name="ck_parking_reservations_dates"),
        sa.CheckConstraint("status IN ('PENDING','CONFIRMED','CANCELLED','COMPLETED','EXPIRED')", name="ck_parking_reservations_status"), schema="parking")
    op.create_table(
        "parking_sessions",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("spot_id", sa.String(36), nullable=False),
        sa.Column("vehicle_id", sa.String(36), nullable=False),
        sa.Column("user_id", sa.String(36), nullable=False),
        sa.Column("reservation_id", sa.String(36), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(30), nullable=False, server_default="ACTIVE"),
        sa.ForeignKeyConstraint(["spot_id"], ["parking.parking_spots.id"], ondelete="RESTRICT", name="fk_parking_sessions_spot"),
        sa.ForeignKeyConstraint(["vehicle_id"], ["parking.vehicles.id"], ondelete="RESTRICT", name="fk_parking_sessions_vehicle"),
        sa.ForeignKeyConstraint(["reservation_id"], ["parking.reservations.id"], ondelete="SET NULL", name="fk_parking_sessions_reservation"),
        sa.CheckConstraint("ended_at IS NULL OR ended_at > started_at", name="ck_parking_sessions_dates"),
        sa.CheckConstraint("status IN ('ACTIVE','ENDED','CANCELLED')", name="ck_parking_sessions_status"), schema="parking")
    op.execute("""ALTER TABLE parking.reservations ADD CONSTRAINT ex_parking_reservations_no_overlap
        EXCLUDE USING gist (spot_id WITH =, tstzrange(start_at, end_at, '[)') WITH &&)
        WHERE (status IN ('PENDING','CONFIRMED'))""")
    op.execute("""ALTER TABLE parking.parking_sessions ADD CONSTRAINT ex_parking_sessions_no_overlap
        EXCLUDE USING gist (spot_id WITH =, tstzrange(started_at, COALESCE(ended_at, 'infinity'::timestamptz), '[)') WITH &&)
        WHERE (status = 'ACTIVE')""")
    op.execute("""CREATE OR REPLACE FUNCTION parking.check_spot_interval_conflict()
        RETURNS trigger AS $$
        BEGIN
            IF TG_TABLE_NAME = 'reservations' AND NEW.status IN ('PENDING','CONFIRMED')
               AND EXISTS (SELECT 1 FROM parking.parking_sessions s WHERE s.spot_id = NEW.spot_id AND s.status = 'ACTIVE'
                           AND s.started_at < NEW.end_at AND COALESCE(s.ended_at, 'infinity'::timestamptz) > NEW.start_at)
            THEN RAISE EXCEPTION 'spot has an active parking session' USING ERRCODE = '23P01'; END IF;
            IF TG_TABLE_NAME = 'parking_sessions' AND NEW.status = 'ACTIVE'
               AND EXISTS (SELECT 1 FROM parking.reservations r WHERE r.spot_id = NEW.spot_id AND r.status IN ('PENDING','CONFIRMED')
                           AND r.start_at < COALESCE(NEW.ended_at, 'infinity'::timestamptz) AND r.end_at > NEW.started_at
                           AND (NEW.reservation_id IS NULL OR r.id <> NEW.reservation_id))
            THEN RAISE EXCEPTION 'spot has an overlapping reservation' USING ERRCODE = '23P01'; END IF;
            RETURN NEW;
        END; $$ LANGUAGE plpgsql""")
    op.execute("""CREATE TRIGGER trg_parking_reservation_conflict
        BEFORE INSERT OR UPDATE ON parking.reservations FOR EACH ROW
        EXECUTE FUNCTION parking.check_spot_interval_conflict()""")
    op.execute("""CREATE TRIGGER trg_parking_session_conflict
        BEFORE INSERT OR UPDATE ON parking.parking_sessions FOR EACH ROW
        EXECUTE FUNCTION parking.check_spot_interval_conflict()""")


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_parking_session_conflict ON parking.parking_sessions")
    op.execute("DROP TRIGGER IF EXISTS trg_parking_reservation_conflict ON parking.reservations")
    op.execute("DROP FUNCTION IF EXISTS parking.check_spot_interval_conflict()")
    op.execute("ALTER TABLE parking.parking_sessions DROP CONSTRAINT IF EXISTS ex_parking_sessions_no_overlap")
    op.execute("ALTER TABLE parking.reservations DROP CONSTRAINT IF EXISTS ex_parking_reservations_no_overlap")
    op.drop_table("parking_sessions", schema="parking")
    op.drop_table("reservations", schema="parking")
    op.drop_table("parking_spots", schema="parking")
    op.drop_table("parking_lots", schema="parking")
    op.drop_table("vehicles", schema="parking")
