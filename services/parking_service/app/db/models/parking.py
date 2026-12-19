"""SQLAlchemy models for the parking bounded context."""

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from services.parking_service.app.db.base import Base


class Vehicle(Base):
    __tablename__ = "vehicles"
    __table_args__ = (UniqueConstraint("plate", name="uq_parking_vehicles_plate"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    plate: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    owner_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    type: Mapped[str] = mapped_column(String(30), nullable=False)


class ParkingLot(Base):
    __tablename__ = "parking_lots"
    __table_args__ = (CheckConstraint("capacity > 0", name="ck_parking_lots_capacity"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    address: Mapped[str] = mapped_column(String(300), nullable=False)
    capacity: Mapped[int] = mapped_column(Integer, nullable=False)


class ParkingSpot(Base):
    __tablename__ = "parking_spots"
    __table_args__ = (
        UniqueConstraint("lot_id", "code", name="uq_parking_spots_lot_code"),
        CheckConstraint(
            "status IN ('AVAILABLE','OCCUPIED','OUT_OF_SERVICE')",
            name="ck_parking_spots_status",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    lot_id: Mapped[str] = mapped_column(
        ForeignKey("parking.parking_lots.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    floor: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    type: Mapped[str] = mapped_column(
        String(30), nullable=False, default="STANDARD", server_default="STANDARD"
    )
    status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="AVAILABLE", server_default="AVAILABLE"
    )


class Reservation(Base):
    __tablename__ = "reservations"
    __table_args__ = (
        CheckConstraint("end_at > start_at", name="ck_parking_reservations_dates"),
        CheckConstraint(
            "status IN ('PENDING','CONFIRMED','CANCELLED','COMPLETED','EXPIRED')",
            name="ck_parking_reservations_status",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    user_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    spot_id: Mapped[str] = mapped_column(
        ForeignKey("parking.parking_spots.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="CONFIRMED", server_default="CONFIRMED"
    )


class ParkingSession(Base):
    __tablename__ = "parking_sessions"
    __table_args__ = (
        CheckConstraint(
            "ended_at IS NULL OR ended_at > started_at",
            name="ck_parking_sessions_dates",
        ),
        CheckConstraint(
            "status IN ('ACTIVE','ENDED','CANCELLED')",
            name="ck_parking_sessions_status",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    spot_id: Mapped[str] = mapped_column(
        ForeignKey("parking.parking_spots.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    vehicle_id: Mapped[str] = mapped_column(
        ForeignKey("parking.vehicles.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    reservation_id: Mapped[str | None] = mapped_column(
        ForeignKey("parking.reservations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="ACTIVE", server_default="ACTIVE"
    )
