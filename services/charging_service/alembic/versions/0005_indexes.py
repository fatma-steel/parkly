"""Charging query indexes."""

from alembic import op

revision = "0005_indexes"
down_revision = "0004_functions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE INDEX IF NOT EXISTS ix_charging_sessions_charger_started ON charging.charging_sessions (charger_id, started_at)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_charging_reservations_charger_start ON charging.reservations (charger_id, start_at)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_charging_reservations_user_created ON charging.reservations (user_id, start_at)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_charging_sessions_user_created ON charging.charging_sessions (user_id, started_at)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_charging_chargers_station_status ON charging.chargers (station_id, status)")


def downgrade() -> None:
    for name in ("ix_charging_chargers_station_status", "ix_charging_sessions_user_created", "ix_charging_reservations_user_created", "ix_charging_reservations_charger_start", "ix_charging_sessions_charger_started"):
        op.execute(f"DROP INDEX IF EXISTS charging.{name}")
