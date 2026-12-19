"""Parking query indexes."""

from alembic import op

revision = "0005_indexes"
down_revision = "0004_functions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE INDEX IF NOT EXISTS ix_parking_sessions_spot_started ON parking.parking_sessions (spot_id, started_at)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_parking_reservations_spot_start ON parking.reservations (spot_id, start_at)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_parking_reservations_user_created ON parking.reservations (user_id, start_at)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_parking_sessions_user_created ON parking.parking_sessions (user_id, started_at)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_parking_spots_status_lot ON parking.parking_spots (status, lot_id)")


def downgrade() -> None:
    for name in ("ix_parking_spots_status_lot", "ix_parking_sessions_user_created", "ix_parking_reservations_user_created", "ix_parking_reservations_spot_start", "ix_parking_sessions_spot_started"):
        op.execute(f"DROP INDEX IF EXISTS parking.{name}")
