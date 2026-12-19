"""PostgreSQL and in-memory persistence adapters for charging."""

from datetime import datetime
from typing import Protocol
from uuid import uuid4

from sqlalchemy import or_, select, text

from py_common.db import SessionFactory
from py_common.errors import ConflictError, NotFoundError
from services.charging_service.app.db.models import Charger, ChargingSession, ChargingStation, Reservation
from services.charging_service.app.schemas.charging import (
    ChargerCreate,
    ChargerResponse,
    ChargingSessionResponse,
    ReservationCreate,
    ReservationResponse,
    SessionEnd,
    SessionStart,
    StationCreate,
    StationResponse,
)


class ChargingRepositoryProtocol(Protocol):
    async def list_stations(self) -> list[StationResponse]: ...
    async def create_station(self, data: StationCreate) -> StationResponse: ...
    async def get_station(self, station_id: str) -> StationResponse | None: ...
    async def list_chargers(self) -> list[ChargerResponse]: ...
    async def create_charger(self, data: ChargerCreate) -> ChargerResponse: ...
    async def get_charger(self, charger_id: str) -> ChargerResponse | None: ...
    async def list_reservations(self, user_id: str) -> list[ReservationResponse]: ...
    async def create_reservation(self, data: ReservationCreate, user_id: str) -> ReservationResponse: ...
    async def get_reservation(self, reservation_id: str) -> ReservationResponse | None: ...
    async def has_reservation_conflict(self, charger_id: str, start_at: datetime, end_at: datetime) -> bool: ...
    async def has_session_conflict(self, charger_id: str, start_at: datetime, end_at: datetime) -> bool: ...
    async def start_session(self, data: SessionStart, user_id: str, started_at: datetime) -> ChargingSessionResponse: ...
    async def get_session(self, session_id: str) -> ChargingSessionResponse | None: ...
    async def end_session(self, session_id: str, data: SessionEnd, ended_at: datetime) -> ChargingSessionResponse: ...
    async def list_active_sessions(self, user_id: str | None = None) -> list[ChargingSessionResponse]: ...


class ChargingRepository:
    """Async SQLAlchemy repository scoped to the ``charging`` schema."""

    @staticmethod
    def _station(item: ChargingStation) -> StationResponse:
        return StationResponse.model_validate(item)

    @staticmethod
    def _charger(item: Charger) -> ChargerResponse:
        return ChargerResponse.model_validate(item)

    @staticmethod
    def _reservation(item: Reservation) -> ReservationResponse:
        return ReservationResponse.model_validate(item)

    @staticmethod
    def _session(item: ChargingSession) -> ChargingSessionResponse:
        return ChargingSessionResponse.model_validate(item)

    async def list_stations(self) -> list[StationResponse]:
        async with SessionFactory() as session:
            rows = (await session.scalars(select(ChargingStation).order_by(ChargingStation.name))).all()
            return [self._station(row) for row in rows]

    async def create_station(self, data: StationCreate) -> StationResponse:
        async with SessionFactory() as session:
            item = ChargingStation(id=str(uuid4()), **data.model_dump())
            session.add(item)
            await session.commit()
            return self._station(item)

    async def get_station(self, station_id: str) -> StationResponse | None:
        async with SessionFactory() as session:
            item = await session.get(ChargingStation, station_id)
            return self._station(item) if item else None

    async def list_chargers(self) -> list[ChargerResponse]:
        async with SessionFactory() as session:
            rows = (await session.scalars(select(Charger).order_by(Charger.code))).all()
            return [self._charger(row) for row in rows]

    async def create_charger(self, data: ChargerCreate) -> ChargerResponse:
        async with SessionFactory() as session:
            if not await session.get(ChargingStation, data.station_id):
                raise NotFoundError("STATION_NOT_FOUND", "Şarj istasyonu bulunamadı")
            duplicate = await session.scalar(select(Charger.id).where(Charger.code == data.code))
            if duplicate:
                raise ConflictError("CHARGER_CODE_EXISTS", "Charger kodu zaten kayıtlı")
            item = Charger(id=str(uuid4()), status="AVAILABLE", **data.model_dump())
            session.add(item)
            await session.commit()
            return self._charger(item)

    async def get_charger(self, charger_id: str) -> ChargerResponse | None:
        async with SessionFactory() as session:
            item = await session.get(Charger, charger_id)
            return self._charger(item) if item else None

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

    async def has_reservation_conflict(self, charger_id: str, start_at: datetime, end_at: datetime) -> bool:
        async with SessionFactory() as session:
            statement = select(Reservation.id).where(
                Reservation.charger_id == charger_id,
                Reservation.status.in_(["PENDING", "CONFIRMED"]),
                Reservation.start_at < end_at,
                Reservation.end_at > start_at,
            )
            return await session.scalar(statement) is not None

    async def has_session_conflict(self, charger_id: str, start_at: datetime, end_at: datetime) -> bool:
        async with SessionFactory() as session:
            statement = select(ChargingSession.id).where(
                ChargingSession.charger_id == charger_id,
                ChargingSession.status == "ACTIVE",
                ChargingSession.started_at < end_at,
                or_(ChargingSession.ended_at.is_(None), ChargingSession.ended_at > start_at),
            )
            return await session.scalar(statement) is not None

    async def start_session(self, data: SessionStart, user_id: str, started_at: datetime) -> ChargingSessionResponse:
        del started_at
        async with SessionFactory() as session:
            await session.execute(
                text("CALL charging.sp_start_charging_session(:charger_id, :vehicle_id, :user_id, :reservation_id)"),
                {
                    "charger_id": data.charger_id,
                    "vehicle_id": data.vehicle_id,
                    "user_id": user_id,
                    "reservation_id": data.reservation_id,
                },
            )
            item = await session.scalar(
                select(ChargingSession)
                .where(
                    ChargingSession.charger_id == data.charger_id,
                    ChargingSession.vehicle_id == data.vehicle_id,
                    ChargingSession.user_id == user_id,
                    ChargingSession.status == "ACTIVE",
                )
                .order_by(ChargingSession.started_at.desc())
            )
            if not item:
                raise ConflictError("SESSION_START_FAILED", "Şarj oturumu başlatılamadı")
            await session.commit()
            return self._session(item)

    async def get_session(self, session_id: str) -> ChargingSessionResponse | None:
        async with SessionFactory() as session:
            item = await session.get(ChargingSession, session_id)
            return self._session(item) if item else None

    async def end_session(self, session_id: str, data: SessionEnd, ended_at: datetime) -> ChargingSessionResponse:
        del ended_at
        async with SessionFactory() as session:
            await session.execute(
                text("CALL charging.sp_end_charging_session(:session_id, :kwh_used)"),
                {"session_id": session_id, "kwh_used": data.kwh_used},
            )
            item = await session.get(ChargingSession, session_id)
            if not item:
                raise NotFoundError("SESSION_NOT_FOUND", "Şarj oturumu bulunamadı")
            await session.commit()
            return self._session(item)

    async def list_active_sessions(self, user_id: str | None = None) -> list[ChargingSessionResponse]:
        async with SessionFactory() as session:
            statement = select(ChargingSession).where(ChargingSession.status == "ACTIVE")
            if user_id:
                statement = statement.where(ChargingSession.user_id == user_id)
            rows = (await session.scalars(statement.order_by(ChargingSession.started_at))).all()
            return [self._session(row) for row in rows]


class InMemoryChargingRepository:
    """Deterministic repository for tests and local API smoke tests."""

    def __init__(self) -> None:
        self.stations: dict[str, StationResponse] = {}
        self.chargers: dict[str, ChargerResponse] = {}
        self.reservations: dict[str, ReservationResponse] = {}
        self.sessions: dict[str, ChargingSessionResponse] = {}

    async def list_stations(self) -> list[StationResponse]:
        return list(self.stations.values())

    async def create_station(self, data: StationCreate) -> StationResponse:
        item = StationResponse(id=str(uuid4()), **data.model_dump())
        self.stations[item.id] = item
        return item

    async def get_station(self, station_id: str) -> StationResponse | None:
        return self.stations.get(station_id)

    async def list_chargers(self) -> list[ChargerResponse]:
        return list(self.chargers.values())

    async def create_charger(self, data: ChargerCreate) -> ChargerResponse:
        if not await self.get_station(data.station_id):
            raise NotFoundError("STATION_NOT_FOUND", "Şarj istasyonu bulunamadı")
        if any(item.code == data.code for item in self.chargers.values()):
            raise ConflictError("CHARGER_CODE_EXISTS", "Charger kodu zaten kayıtlı")
        item = ChargerResponse(id=str(uuid4()), status="AVAILABLE", **data.model_dump())
        self.chargers[item.id] = item
        return item

    async def get_charger(self, charger_id: str) -> ChargerResponse | None:
        return self.chargers.get(charger_id)

    async def list_reservations(self, user_id: str) -> list[ReservationResponse]:
        return [item for item in self.reservations.values() if item.user_id == user_id]

    async def get_reservation(self, reservation_id: str) -> ReservationResponse | None:
        return self.reservations.get(reservation_id)

    async def create_reservation(self, data: ReservationCreate, user_id: str) -> ReservationResponse:
        item = ReservationResponse(id=str(uuid4()), user_id=user_id, status="CONFIRMED", **data.model_dump())
        self.reservations[item.id] = item
        return item

    async def has_reservation_conflict(self, charger_id: str, start_at: datetime, end_at: datetime) -> bool:
        return any(
            item.charger_id == charger_id
            and item.status in {"PENDING", "CONFIRMED"}
            and item.start_at < end_at
            and start_at < item.end_at
            for item in self.reservations.values()
        )

    async def has_session_conflict(self, charger_id: str, start_at: datetime, end_at: datetime) -> bool:
        return any(
            item.charger_id == charger_id
            and item.status == "ACTIVE"
            and item.started_at < end_at
            and (item.ended_at is None or item.ended_at > start_at)
            for item in self.sessions.values()
        )

    async def start_session(self, data: SessionStart, user_id: str, started_at: datetime) -> ChargingSessionResponse:
        item = ChargingSessionResponse(
            id=str(uuid4()),
            charger_id=data.charger_id,
            vehicle_id=data.vehicle_id,
            user_id=user_id,
            reservation_id=data.reservation_id,
            started_at=started_at,
            ended_at=None,
            kwh_used=0,
            status="ACTIVE",
        )
        self.sessions[item.id] = item
        self.chargers[data.charger_id] = self.chargers[data.charger_id].model_copy(
            update={"status": "CHARGING"}
        )
        return item

    async def get_session(self, session_id: str) -> ChargingSessionResponse | None:
        return self.sessions.get(session_id)

    async def end_session(self, session_id: str, data: SessionEnd, ended_at: datetime) -> ChargingSessionResponse:
        item = await self.get_session(session_id)
        if not item:
            raise NotFoundError("SESSION_NOT_FOUND", "Şarj oturumu bulunamadı")
        if item.status != "ACTIVE":
            raise ConflictError("SESSION_CLOSED", "Şarj oturumu zaten kapalı")
        updated = item.model_copy(update={"ended_at": ended_at, "kwh_used": data.kwh_used, "status": "ENDED"})
        self.sessions[session_id] = updated
        self.chargers[item.charger_id] = self.chargers[item.charger_id].model_copy(
            update={"status": "AVAILABLE"}
        )
        if item.reservation_id and item.reservation_id in self.reservations:
            reservation = self.reservations[item.reservation_id]
            self.reservations[item.reservation_id] = reservation.model_copy(update={"status": "COMPLETED"})
        return updated

    async def list_active_sessions(self, user_id: str | None = None) -> list[ChargingSessionResponse]:
        return [
            item
            for item in self.sessions.values()
            if item.status == "ACTIVE" and (user_id is None or item.user_id == user_id)
        ]
