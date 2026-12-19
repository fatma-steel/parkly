"""Persistence adapters for the parking service."""

from datetime import datetime
from typing import Protocol
from uuid import uuid4

from sqlalchemy import or_, select, text

from py_common.db import SessionFactory
from py_common.errors import ConflictError, NotFoundError
from services.parking_service.app.db.models import ParkingLot, ParkingSession, ParkingSpot, Reservation, Vehicle
from services.parking_service.app.schemas.parking import (
    LotCreate,
    LotResponse,
    ParkingSessionResponse,
    ReservationCreate,
    ReservationResponse,
    SessionStart,
    SpotCreate,
    SpotResponse,
    VehicleCreate,
    VehicleResponse,
)


class ParkingRepositoryProtocol(Protocol):
    async def list_lots(self) -> list[LotResponse]: ...
    async def create_lot(self, data: LotCreate) -> LotResponse: ...
    async def get_lot(self, lot_id: str) -> LotResponse | None: ...
    async def list_spots(self, only_available: bool = False) -> list[SpotResponse]: ...
    async def create_spot(self, data: SpotCreate) -> SpotResponse: ...
    async def get_spot(self, spot_id: str) -> SpotResponse | None: ...
    async def update_spot_status(self, spot_id: str, status: str) -> SpotResponse: ...
    async def list_vehicles(self, owner_id: str | None = None) -> list[VehicleResponse]: ...
    async def create_vehicle(self, data: VehicleCreate, owner_id: str) -> VehicleResponse: ...
    async def get_vehicle(self, vehicle_id: str) -> VehicleResponse | None: ...
    async def list_reservations(self, user_id: str) -> list[ReservationResponse]: ...
    async def get_reservation(self, reservation_id: str) -> ReservationResponse | None: ...
    async def create_reservation(self, data: ReservationCreate, user_id: str) -> ReservationResponse: ...
    async def cancel_reservation(self, reservation_id: str, user_id: str) -> ReservationResponse: ...
    async def has_reservation_conflict(self, spot_id: str, start_at: datetime, end_at: datetime) -> bool: ...
    async def has_session_conflict(self, spot_id: str, start_at: datetime, end_at: datetime) -> bool: ...
    async def start_session(self, data: SessionStart, user_id: str, started_at: datetime) -> ParkingSessionResponse: ...
    async def get_session(self, session_id: str) -> ParkingSessionResponse | None: ...
    async def end_session(self, session_id: str, ended_at: datetime) -> ParkingSessionResponse: ...
    async def list_active_sessions(self, user_id: str | None = None) -> list[ParkingSessionResponse]: ...


class ParkingRepository:
    """Async SQLAlchemy repository using only the ``parking`` schema."""

    @staticmethod
    def _lot(item: ParkingLot) -> LotResponse:
        return LotResponse.model_validate(item)

    @staticmethod
    def _spot(item: ParkingSpot) -> SpotResponse:
        return SpotResponse.model_validate(item)

    @staticmethod
    def _vehicle(item: Vehicle) -> VehicleResponse:
        return VehicleResponse.model_validate(item)

    @staticmethod
    def _reservation(item: Reservation) -> ReservationResponse:
        return ReservationResponse.model_validate(item)

    @staticmethod
    def _session(item: ParkingSession) -> ParkingSessionResponse:
        return ParkingSessionResponse.model_validate(item)

    async def list_lots(self) -> list[LotResponse]:
        async with SessionFactory() as session:
            rows = (await session.scalars(select(ParkingLot).order_by(ParkingLot.name))).all()
            return [self._lot(row) for row in rows]

    async def create_lot(self, data: LotCreate) -> LotResponse:
        async with SessionFactory() as session:
            item = ParkingLot(id=str(uuid4()), **data.model_dump())
            session.add(item)
            await session.commit()
            return self._lot(item)

    async def get_lot(self, lot_id: str) -> LotResponse | None:
        async with SessionFactory() as session:
            item = await session.get(ParkingLot, lot_id)
            return self._lot(item) if item else None

    async def list_spots(self, only_available: bool = False) -> list[SpotResponse]:
        async with SessionFactory() as session:
            statement = select(ParkingSpot).order_by(ParkingSpot.code)
            if only_available:
                statement = statement.where(ParkingSpot.status == "AVAILABLE")
            rows = (await session.scalars(statement)).all()
            return [self._spot(row) for row in rows]

    async def create_spot(self, data: SpotCreate) -> SpotResponse:
        async with SessionFactory() as session:
            if not await session.get(ParkingLot, data.lot_id):
                raise NotFoundError("LOT_NOT_FOUND", "Otopark bulunamadı")
            duplicate = await session.scalar(
                select(ParkingSpot.id).where(
                    ParkingSpot.lot_id == data.lot_id,
                    ParkingSpot.code == data.code,
                )
            )
            if duplicate:
                raise ConflictError("SPOT_CODE_EXISTS", "Bu otoparkta spot kodu zaten kullanılıyor")
            item = ParkingSpot(id=str(uuid4()), **data.model_dump())
            session.add(item)
            await session.commit()
            return self._spot(item)

    async def get_spot(self, spot_id: str) -> SpotResponse | None:
        async with SessionFactory() as session:
            item = await session.get(ParkingSpot, spot_id)
            return self._spot(item) if item else None

    async def update_spot_status(self, spot_id: str, status: str) -> SpotResponse:
        async with SessionFactory() as session:
            item = await session.get(ParkingSpot, spot_id)
            if not item:
                raise NotFoundError("SPOT_NOT_FOUND", "Park spotu bulunamadı")
            item.status = status
            await session.commit()
            return self._spot(item)

    async def list_vehicles(self, owner_id: str | None = None) -> list[VehicleResponse]:
        async with SessionFactory() as session:
            statement = select(Vehicle).order_by(Vehicle.plate)
            if owner_id:
                statement = statement.where(Vehicle.owner_id == owner_id)
            rows = (await session.scalars(statement)).all()
            return [self._vehicle(row) for row in rows]

    async def create_vehicle(self, data: VehicleCreate, owner_id: str) -> VehicleResponse:
        async with SessionFactory() as session:
            existing = await session.scalar(select(Vehicle.id).where(Vehicle.plate == data.plate))
            if existing:
                raise ConflictError("VEHICLE_PLATE_EXISTS", "Plaka zaten kayıtlı")
            item = Vehicle(id=str(uuid4()), owner_id=owner_id, **data.model_dump())
            session.add(item)
            await session.commit()
            return self._vehicle(item)

    async def get_vehicle(self, vehicle_id: str) -> VehicleResponse | None:
        async with SessionFactory() as session:
            item = await session.get(Vehicle, vehicle_id)
            return self._vehicle(item) if item else None

    async def list_reservations(self, user_id: str) -> list[ReservationResponse]:
        async with SessionFactory() as session:
            rows = (
                await session.scalars(
                    select(Reservation)
                    .where(Reservation.user_id == user_id)
                    .order_by(Reservation.start_at)
                )
            ).all()
            return [self._reservation(row) for row in rows]

    async def get_reservation(self, reservation_id: str) -> ReservationResponse | None:
        async with SessionFactory() as session:
            item = await session.get(Reservation, reservation_id)
            return self._reservation(item) if item else None

    async def create_reservation(self, data: ReservationCreate, user_id: str) -> ReservationResponse:
        async with SessionFactory() as session:
            item = Reservation(id=str(uuid4()), user_id=user_id, status="CONFIRMED", **data.model_dump())
            session.add(item)
            await session.commit()
            return self._reservation(item)

    async def cancel_reservation(self, reservation_id: str, user_id: str) -> ReservationResponse:
        async with SessionFactory() as session:
            item = await session.get(Reservation, reservation_id)
            if not item or item.user_id != user_id:
                raise NotFoundError("RESERVATION_NOT_FOUND", "Rezervasyon bulunamadı")
            if item.status in {"CANCELLED", "COMPLETED", "EXPIRED"}:
                raise ConflictError("RESERVATION_CLOSED", "Rezervasyon artık iptal edilemez")
            item.status = "CANCELLED"
            await session.commit()
            return self._reservation(item)

    async def has_reservation_conflict(self, spot_id: str, start_at: datetime, end_at: datetime) -> bool:
        async with SessionFactory() as session:
            statement = select(Reservation.id).where(
                Reservation.spot_id == spot_id,
                Reservation.status.in_(["PENDING", "CONFIRMED"]),
                Reservation.start_at < end_at,
                Reservation.end_at > start_at,
            )
            return await session.scalar(statement) is not None

    async def has_session_conflict(self, spot_id: str, start_at: datetime, end_at: datetime) -> bool:
        async with SessionFactory() as session:
            statement = select(ParkingSession.id).where(
                ParkingSession.spot_id == spot_id,
                ParkingSession.status == "ACTIVE",
                ParkingSession.started_at < end_at,
                or_(ParkingSession.ended_at.is_(None), ParkingSession.ended_at > start_at),
            )
            return await session.scalar(statement) is not None

    async def start_session(self, data: SessionStart, user_id: str, started_at: datetime) -> ParkingSessionResponse:
        del started_at
        async with SessionFactory() as session:
            await session.execute(
                text("CALL parking.sp_start_parking_session(:spot_id, :vehicle_id, :user_id, :reservation_id)"),
                {
                    "spot_id": data.spot_id,
                    "vehicle_id": data.vehicle_id,
                    "user_id": user_id,
                    "reservation_id": data.reservation_id,
                },
            )
            item = await session.scalar(
                select(ParkingSession)
                .where(
                    ParkingSession.spot_id == data.spot_id,
                    ParkingSession.vehicle_id == data.vehicle_id,
                    ParkingSession.user_id == user_id,
                    ParkingSession.status == "ACTIVE",
                )
                .order_by(ParkingSession.started_at.desc())
            )
            if not item:
                raise ConflictError("SESSION_START_FAILED", "Park oturumu başlatılamadı")
            await session.commit()
            return self._session(item)

    async def get_session(self, session_id: str) -> ParkingSessionResponse | None:
        async with SessionFactory() as session:
            item = await session.get(ParkingSession, session_id)
            return self._session(item) if item else None

    async def end_session(self, session_id: str, ended_at: datetime) -> ParkingSessionResponse:
        del ended_at
        async with SessionFactory() as session:
            await session.execute(
                text("CALL parking.sp_end_parking_session(:session_id)"),
                {"session_id": session_id},
            )
            item = await session.get(ParkingSession, session_id)
            if not item:
                raise NotFoundError("SESSION_NOT_FOUND", "Park oturumu bulunamadı")
            await session.commit()
            return self._session(item)

    async def list_active_sessions(self, user_id: str | None = None) -> list[ParkingSessionResponse]:
        async with SessionFactory() as session:
            statement = select(ParkingSession).where(ParkingSession.status == "ACTIVE")
            if user_id:
                statement = statement.where(ParkingSession.user_id == user_id)
            rows = (await session.scalars(statement.order_by(ParkingSession.started_at))).all()
            return [self._session(row) for row in rows]


class InMemoryParkingRepository:
    """Repository used by unit tests and local API smoke tests."""

    def __init__(self) -> None:
        self.lots: dict[str, LotResponse] = {}
        self.spots: dict[str, SpotResponse] = {}
        self.vehicles: dict[str, VehicleResponse] = {}
        self.reservations: dict[str, ReservationResponse] = {}
        self.sessions: dict[str, ParkingSessionResponse] = {}

    async def list_lots(self) -> list[LotResponse]:
        return list(self.lots.values())

    async def create_lot(self, data: LotCreate) -> LotResponse:
        item = LotResponse(id=str(uuid4()), **data.model_dump())
        self.lots[item.id] = item
        return item

    async def get_lot(self, lot_id: str) -> LotResponse | None:
        return self.lots.get(lot_id)

    async def list_spots(self, only_available: bool = False) -> list[SpotResponse]:
        values = list(self.spots.values())
        return [item for item in values if not only_available or item.status == "AVAILABLE"]

    async def create_spot(self, data: SpotCreate) -> SpotResponse:
        if not await self.get_lot(data.lot_id):
            raise NotFoundError("LOT_NOT_FOUND", "Otopark bulunamadı")
        if any(item.lot_id == data.lot_id and item.code == data.code for item in self.spots.values()):
            raise ConflictError("SPOT_CODE_EXISTS", "Bu otoparkta spot kodu zaten kullanılıyor")
        item = SpotResponse(id=str(uuid4()), status="AVAILABLE", **data.model_dump())
        self.spots[item.id] = item
        return item

    async def get_spot(self, spot_id: str) -> SpotResponse | None:
        return self.spots.get(spot_id)

    async def update_spot_status(self, spot_id: str, status: str) -> SpotResponse:
        item = await self.get_spot(spot_id)
        if not item:
            raise NotFoundError("SPOT_NOT_FOUND", "Park spotu bulunamadı")
        self.spots[spot_id] = item.model_copy(update={"status": status})
        return self.spots[spot_id]

    async def list_vehicles(self, owner_id: str | None = None) -> list[VehicleResponse]:
        values = list(self.vehicles.values())
        return [item for item in values if owner_id is None or item.owner_id == owner_id]

    async def create_vehicle(self, data: VehicleCreate, owner_id: str) -> VehicleResponse:
        if any(item.plate == data.plate for item in self.vehicles.values()):
            raise ConflictError("VEHICLE_PLATE_EXISTS", "Plaka zaten kayıtlı")
        item = VehicleResponse(id=str(uuid4()), owner_id=owner_id, **data.model_dump())
        self.vehicles[item.id] = item
        return item

    async def get_vehicle(self, vehicle_id: str) -> VehicleResponse | None:
        return self.vehicles.get(vehicle_id)

    async def list_reservations(self, user_id: str) -> list[ReservationResponse]:
        return [item for item in self.reservations.values() if item.user_id == user_id]

    async def get_reservation(self, reservation_id: str) -> ReservationResponse | None:
        return self.reservations.get(reservation_id)

    async def create_reservation(self, data: ReservationCreate, user_id: str) -> ReservationResponse:
        item = ReservationResponse(id=str(uuid4()), user_id=user_id, status="CONFIRMED", **data.model_dump())
        self.reservations[item.id] = item
        return item

    async def cancel_reservation(self, reservation_id: str, user_id: str) -> ReservationResponse:
        item = await self.get_reservation(reservation_id)
        if not item or item.user_id != user_id:
            raise NotFoundError("RESERVATION_NOT_FOUND", "Rezervasyon bulunamadı")
        if item.status in {"CANCELLED", "COMPLETED", "EXPIRED"}:
            raise ConflictError("RESERVATION_CLOSED", "Rezervasyon artık iptal edilemez")
        item = item.model_copy(update={"status": "CANCELLED"})
        self.reservations[reservation_id] = item
        return item

    async def has_reservation_conflict(self, spot_id: str, start_at: datetime, end_at: datetime) -> bool:
        return any(
            item.spot_id == spot_id
            and item.status in {"PENDING", "CONFIRMED"}
            and item.start_at < end_at
            and start_at < item.end_at
            for item in self.reservations.values()
        )

    async def has_session_conflict(self, spot_id: str, start_at: datetime, end_at: datetime) -> bool:
        return any(
            item.spot_id == spot_id
            and item.status == "ACTIVE"
            and item.started_at < end_at
            and (item.ended_at is None or item.ended_at > start_at)
            for item in self.sessions.values()
        )

    async def start_session(self, data: SessionStart, user_id: str, started_at: datetime) -> ParkingSessionResponse:
        item = ParkingSessionResponse(
            id=str(uuid4()),
            spot_id=data.spot_id,
            vehicle_id=data.vehicle_id,
            user_id=user_id,
            reservation_id=data.reservation_id,
            started_at=started_at,
            status="ACTIVE",
        )
        self.sessions[item.id] = item
        await self.update_spot_status(data.spot_id, "OCCUPIED")
        return item

    async def get_session(self, session_id: str) -> ParkingSessionResponse | None:
        return self.sessions.get(session_id)

    async def end_session(self, session_id: str, ended_at: datetime) -> ParkingSessionResponse:
        item = await self.get_session(session_id)
        if not item:
            raise NotFoundError("SESSION_NOT_FOUND", "Park oturumu bulunamadı")
        if item.status != "ACTIVE":
            raise ConflictError("SESSION_CLOSED", "Park oturumu zaten kapalı")
        updated = item.model_copy(update={"ended_at": ended_at, "status": "ENDED"})
        self.sessions[session_id] = updated
        await self.update_spot_status(item.spot_id, "AVAILABLE")
        if item.reservation_id and item.reservation_id in self.reservations:
            reservation = self.reservations[item.reservation_id]
            self.reservations[item.reservation_id] = reservation.model_copy(update={"status": "COMPLETED"})
        return updated

    async def list_active_sessions(self, user_id: str | None = None) -> list[ParkingSessionResponse]:
        return [
            item
            for item in self.sessions.values()
            if item.status == "ACTIVE" and (user_id is None or item.user_id == user_id)
        ]
