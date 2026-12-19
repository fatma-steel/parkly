"""Parking business rules: conflicts, ownership and session state transitions."""

from datetime import datetime, timezone
from typing import Any

from py_common.config import settings
from py_common.errors import ConflictError, ForbiddenError, NotFoundError
from py_common.http import ServiceClient
from py_common.pagination import Page, page_slice
from services.parking_service.app.db.repositories.parking import ParkingRepositoryProtocol
from services.parking_service.app.schemas.parking import (
    LotCreate,
    LotResponse,
    ParkingSessionResponse,
    ReservationCreate,
    ReservationResponse,
    SessionEndResponse,
    SessionStart,
    SpotCreate,
    SpotResponse,
    SpotStatusUpdate,
    VehicleCreate,
    VehicleResponse,
)


class ParkingService:
    """Application service; routes never access repository objects directly."""

    def __init__(
        self,
        repository: ParkingRepositoryProtocol,
        billing_client: ServiceClient | Any | None = None,
        notification_client: ServiceClient | Any | None = None,
    ) -> None:
        self.repo = repository
        self.billing_client = billing_client
        self.notification_client = notification_client
        self._idempotency: dict[str, ParkingSessionResponse] = {}

    async def _notify(self, user_id: str, event_type: str, title: str, body: str) -> None:
        """Publish a best-effort notification without undoing the local transaction."""
        if self.notification_client is None:
            return
        try:
            await self.notification_client.post(
                "/api/v1/notifications/notify",
                headers={"X-Internal-Token": settings.internal_token},
                json={
                    "user_id": user_id,
                    "type": event_type,
                    "title": title,
                    "body": body,
                    "channel": "IN_APP",
                },
            )
        except Exception:
            # Saga-lite: notification delivery can be retried from event/audit logs.
            return

    async def list_lots(self, page: int, size: int) -> Page[LotResponse]:
        return page_slice(await self.repo.list_lots(), page, size)

    async def create_lot(self, data: LotCreate) -> LotResponse:
        return await self.repo.create_lot(data)

    async def list_spots(self, page: int, size: int) -> Page[SpotResponse]:
        return page_slice(await self.repo.list_spots(), page, size)

    async def create_spot(self, data: SpotCreate) -> SpotResponse:
        if not await self.repo.get_lot(data.lot_id):
            raise NotFoundError("LOT_NOT_FOUND", "Otopark bulunamadı")
        return await self.repo.create_spot(data)

    async def update_spot_status(self, spot_id: str, data: SpotStatusUpdate) -> SpotResponse:
        spot = await self.repo.get_spot(spot_id)
        if not spot:
            raise NotFoundError("SPOT_NOT_FOUND", "Park spotu bulunamadı")
        if spot.status == "OCCUPIED" and data.status == "AVAILABLE":
            if await self.repo.has_session_conflict(spot_id, datetime.now(timezone.utc), datetime.now(timezone.utc)):
                raise ConflictError("ACTIVE_SESSION", "Aktif oturum bulunan spot boşaltılamaz")
        return await self.repo.update_spot_status(spot_id, data.status)

    async def list_vehicles(self, user_id: str) -> list[VehicleResponse]:
        return await self.repo.list_vehicles(user_id)

    async def create_vehicle(self, data: VehicleCreate, user_id: str) -> VehicleResponse:
        return await self.repo.create_vehicle(data, user_id)

    async def reserve(self, data: ReservationCreate, user_id: str) -> ReservationResponse:
        spot = await self.repo.get_spot(data.spot_id)
        if not spot:
            raise NotFoundError("SPOT_NOT_FOUND", "Park spotu bulunamadı")
        if data.end_at <= data.start_at:
            raise ConflictError("INVALID_RESERVATION_RANGE", "Bitiş zamanı başlangıçtan sonra olmalıdır")
        if await self.repo.has_reservation_conflict(data.spot_id, data.start_at, data.end_at):
            raise ConflictError("RESERVATION_CONFLICT", "Park spotu bu zaman aralığında rezerve")
        if await self.repo.has_session_conflict(data.spot_id, data.start_at, data.end_at):
            raise ConflictError("SESSION_CONFLICT", "Park spotunda aktif oturum çakışması var")
        return await self.repo.create_reservation(data, user_id)

    async def reservations_me(self, user_id: str) -> list[ReservationResponse]:
        return await self.repo.list_reservations(user_id)

    async def cancel_reservation(self, reservation_id: str, user_id: str) -> ReservationResponse:
        return await self.repo.cancel_reservation(reservation_id, user_id)

    async def start_session(
        self,
        data: SessionStart,
        user_id: str,
        idempotency_key: str | None = None,
    ) -> ParkingSessionResponse:
        if idempotency_key and idempotency_key in self._idempotency:
            return self._idempotency[idempotency_key]

        spot = await self.repo.get_spot(data.spot_id)
        if not spot:
            raise NotFoundError("SPOT_NOT_FOUND", "Park spotu bulunamadı")
        if spot.status != "AVAILABLE":
            raise ConflictError("SPOT_UNAVAILABLE", "Park spotu kullanılamıyor")
        vehicle = await self.repo.get_vehicle(data.vehicle_id)
        if not vehicle:
            raise NotFoundError("VEHICLE_NOT_FOUND", "Araç bulunamadı")
        if vehicle.owner_id != user_id:
            raise ForbiddenError("VEHICLE_OWNER_REQUIRED", "Araç yalnızca sahibi tarafından kullanılabilir")

        now = datetime.now(timezone.utc)
        if await self.repo.has_session_conflict(data.spot_id, now, now):
            raise ConflictError("SESSION_CONFLICT", "Park spotunda aktif oturum var")

        if data.reservation_id:
            reservation = await self.repo.get_reservation(data.reservation_id)
            if not reservation or reservation.user_id != user_id:
                raise NotFoundError("RESERVATION_NOT_FOUND", "Rezervasyon bulunamadı")
            if reservation.spot_id != data.spot_id or reservation.status != "CONFIRMED":
                raise ConflictError("RESERVATION_INVALID", "Rezervasyon bu spot için kullanılamaz")
            if not reservation.start_at <= now <= reservation.end_at:
                raise ConflictError("RESERVATION_NOT_ACTIVE", "Rezervasyon zaman aralığı dışında")
        elif await self.repo.has_reservation_conflict(data.spot_id, now, now):
            raise ConflictError("RESERVATION_CONFLICT", "Spotta aktif rezervasyon bulunuyor")

        result = await self.repo.start_session(data, user_id, now)
        if idempotency_key:
            self._idempotency[idempotency_key] = result
        await self._notify(
            user_id,
            "PARKING_SESSION_STARTED",
            "Park oturumu başladı",
            f"Park oturumunuz başladı: {result.id}",
        )
        return result

    async def end_session(self, session_id: str, user_id: str) -> SessionEndResponse:
        item = await self.repo.get_session(session_id)
        if not item or item.user_id != user_id:
            raise NotFoundError("SESSION_NOT_FOUND", "Park oturumu bulunamadı")
        if item.status != "ACTIVE":
            raise ConflictError("SESSION_CLOSED", "Park oturumu zaten kapalı")

        ended_at = datetime.now(timezone.utc)
        result = await self.repo.end_session(session_id, ended_at)
        duration = max(0, int((result.ended_at - result.started_at).total_seconds() // 60))
        fee: float | None = None
        if self.billing_client is not None:
            try:
                response = await self.billing_client.post(
                    "/api/v1/billing/parking-fee/calc",
                    headers={"X-Internal-Token": settings.internal_token} if settings.internal_token else None,
                    json={
                        "session_id": result.id,
                        "started_at": result.started_at.isoformat(),
                        "ended_at": result.ended_at.isoformat(),
                        "quantity": duration / 60,
                    },
                )
                payload = response.json()
                fee = float(payload.get("amount", 0))
            except Exception:
                # Parking state is committed locally; billing can retry asynchronously.
                fee = None
        await self._notify(
            user_id,
            "PARKING_SESSION_ENDED",
            "Park oturumu tamamlandı",
            f"Park oturumunuz tamamlandı: {result.id}. Süre: {duration} dakika.",
        )
        return SessionEndResponse(**result.model_dump(), duration_minutes=duration, fee=fee)

    async def close(self) -> None:
        """Close owned HTTP clients during application shutdown."""
        for client in (self.billing_client, self.notification_client):
            if isinstance(client, ServiceClient):
                await client.aclose()

    async def active_sessions(self, user_id: str) -> list[ParkingSessionResponse]:
        return await self.repo.list_active_sessions(user_id)
