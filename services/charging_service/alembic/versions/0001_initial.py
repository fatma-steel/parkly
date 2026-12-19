"""Charging tables, foreign keys and overlap constraints."""

from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS charging")
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")
    op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")
    op.create_table(
        "charging_stations",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("address", sa.String(300), nullable=False),
        sa.Column("lot_id", sa.String(36), nullable=True), schema="charging")
    op.create_table(
        "chargers",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("station_id", sa.String(36), nullable=False),
        sa.Column("code", sa.String(50), nullable=False),
        sa.Column("power_kw", sa.Numeric(10, 2), nullable=False),
        sa.Column("connector_type", sa.String(30), nullable=False),
        sa.Column("status", sa.String(30), nullable=False, server_default="AVAILABLE"),
        sa.ForeignKeyConstraint(["station_id"], ["charging.charging_stations.id"], ondelete="CASCADE", name="fk_charging_chargers_station"),
        sa.UniqueConstraint("code", name="uq_charging_chargers_code"),
        sa.CheckConstraint("power_kw > 0", name="ck_charging_chargers_power"),
        sa.CheckConstraint("status IN ('AVAILABLE','CHARGING','OUT_OF_SERVICE','FAULT')", name="ck_charging_chargers_status"), schema="charging")
    op.create_table(
        "reservations",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("user_id", sa.String(36), nullable=False),
        sa.Column("charger_id", sa.String(36), nullable=False),
        sa.Column("start_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(30), nullable=False, server_default="CONFIRMED"),
        sa.ForeignKeyConstraint(["charger_id"], ["charging.chargers.id"], ondelete="CASCADE", name="fk_charging_reservations_charger"),
        sa.CheckConstraint("end_at > start_at", name="ck_charging_reservations_dates"),
        sa.CheckConstraint("status IN ('PENDING','CONFIRMED','CANCELLED','COMPLETED','EXPIRED')", name="ck_charging_reservations_status"), schema="charging")
    op.create_table(
        "charging_sessions",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("charger_id", sa.String(36), nullable=False),
        sa.Column("vehicle_id", sa.String(36), nullable=False),
        sa.Column("user_id", sa.String(36), nullable=False),
        sa.Column("reservation_id", sa.String(36), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("kwh_used", sa.Numeric(12, 3), nullable=False, server_default="0"),
        sa.Column("status", sa.String(30), nullable=False, server_default="ACTIVE"),
        sa.ForeignKeyConstraint(["charger_id"], ["charging.chargers.id"], ondelete="RESTRICT", name="fk_charging_sessions_charger"),
        sa.ForeignKeyConstraint(["reservation_id"], ["charging.reservations.id"], ondelete="SET NULL", name="fk_charging_sessions_reservation"),
        sa.CheckConstraint("kwh_used >= 0", name="ck_charging_sessions_kwh_used"),
        sa.CheckConstraint("ended_at IS NULL OR ended_at > started_at", name="ck_charging_sessions_dates"),
        sa.CheckConstraint("status IN ('ACTIVE','ENDED','CANCELLED')", name="ck_charging_sessions_status"), schema="charging")
    op.execute("""ALTER TABLE charging.reservations ADD CONSTRAINT ex_charging_reservations_no_overlap
        EXCLUDE USING gist (charger_id WITH =, tstzrange(start_at, end_at, '[)') WITH &&)
        WHERE (status IN ('PENDING','CONFIRMED'))""")
    op.execute("""ALTER TABLE charging.charging_sessions ADD CONSTRAINT ex_charging_sessions_no_overlap
        EXCLUDE USING gist (charger_id WITH =, tstzrange(started_at, COALESCE(ended_at, 'infinity'::timestamptz), '[)') WITH &&)
        WHERE (status = 'ACTIVE')""")
    op.execute("""CREATE OR REPLACE FUNCTION charging.check_charger_interval_conflict()
        RETURNS trigger AS $$
        BEGIN
            IF TG_TABLE_NAME = 'reservations' AND NEW.status IN ('PENDING','CONFIRMED')
               AND EXISTS (SELECT 1 FROM charging.charging_sessions s WHERE s.charger_id = NEW.charger_id AND s.status = 'ACTIVE'
                           AND s.started_at < NEW.end_at AND COALESCE(s.ended_at, 'infinity'::timestamptz) > NEW.start_at)
            THEN RAISE EXCEPTION 'charger has an active charging session' USING ERRCODE = '23P01'; END IF;
            IF TG_TABLE_NAME = 'charging_sessions' AND NEW.status = 'ACTIVE'
               AND EXISTS (SELECT 1 FROM charging.reservations r WHERE r.charger_id = NEW.charger_id AND r.status IN ('PENDING','CONFIRMED')
                           AND r.start_at < COALESCE(NEW.ended_at, 'infinity'::timestamptz) AND r.end_at > NEW.started_at
                           AND (NEW.reservation_id IS NULL OR r.id <> NEW.reservation_id))
            THEN RAISE EXCEPTION 'charger has an overlapping reservation' USING ERRCODE = '23P01'; END IF;
            RETURN NEW;
        END; $$ LANGUAGE plpgsql""")
    op.execute("""CREATE TRIGGER trg_charging_reservation_conflict
        BEFORE INSERT OR UPDATE ON charging.reservations FOR EACH ROW
        EXECUTE FUNCTION charging.check_charger_interval_conflict()""")
    op.execute("""CREATE TRIGGER trg_charging_session_conflict
        BEFORE INSERT OR UPDATE ON charging.charging_sessions FOR EACH ROW
        EXECUTE FUNCTION charging.check_charger_interval_conflict()""")


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_charging_session_conflict ON charging.charging_sessions")
    op.execute("DROP TRIGGER IF EXISTS trg_charging_reservation_conflict ON charging.reservations")
    op.execute("DROP FUNCTION IF EXISTS charging.check_charger_interval_conflict()")
    op.execute("ALTER TABLE charging.charging_sessions DROP CONSTRAINT IF EXISTS ex_charging_sessions_no_overlap")
    op.execute("ALTER TABLE charging.reservations DROP CONSTRAINT IF EXISTS ex_charging_reservations_no_overlap")
    op.drop_table("charging_sessions", schema="charging")
    op.drop_table("reservations", schema="charging")
    op.drop_table("chargers", schema="charging")
    op.drop_table("charging_stations", schema="charging")
