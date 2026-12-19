"""SQLAlchemy models for the charging bounded context."""

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from services.charging_service.app.db.base import Base


class ChargingStation(Base):
    __tablename__ = "charging_stations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    address: Mapped[str] = mapped_column(String(300), nullable=False)
    lot_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)


class Charger(Base):
    __tablename__ = "chargers"
    __table_args__ = (
        UniqueConstraint("code", name="uq_charging_chargers_code"),
        CheckConstraint("power_kw > 0", name="ck_charging_chargers_power"),
        CheckConstraint(
            "status IN ('AVAILABLE','CHARGING','OUT_OF_SERVICE','FAULT')",
            name="ck_charging_chargers_status",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    station_id: Mapped[str] = mapped_column(
        ForeignKey("charging.charging_stations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    code: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    power_kw: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    connector_type: Mapped[str] = mapped_column(String(30), nullable=False)
    status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="AVAILABLE", server_default="AVAILABLE"
    )


class Reservation(Base):
    __tablename__ = "reservations"
    __table_args__ = (
        CheckConstraint("end_at > start_at", name="ck_charging_reservations_dates"),
        CheckConstraint(
            "status IN ('PENDING','CONFIRMED','CANCELLED','COMPLETED','EXPIRED')",
            name="ck_charging_reservations_status",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    user_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    charger_id: Mapped[str] = mapped_column(
        ForeignKey("charging.chargers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="CONFIRMED", server_default="CONFIRMED"
    )


class ChargingSession(Base):
    __tablename__ = "charging_sessions"
    __table_args__ = (
        CheckConstraint("kwh_used >= 0", name="ck_charging_sessions_kwh_used"),
        CheckConstraint(
            "ended_at IS NULL OR ended_at > started_at",
            name="ck_charging_sessions_dates",
        ),
        CheckConstraint(
            "status IN ('ACTIVE','ENDED','CANCELLED')",
            name="ck_charging_sessions_status",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    charger_id: Mapped[str] = mapped_column(
        ForeignKey("charging.chargers.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    vehicle_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    user_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    reservation_id: Mapped[str | None] = mapped_column(
        ForeignKey("charging.reservations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    kwh_used: Mapped[float] = mapped_column(Numeric(12, 3), nullable=False, default=0, server_default="0")
    status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="ACTIVE", server_default="ACTIVE"
    )
