"""Charging business rules and session state transitions."""

from datetime import datetime, timezone
from typing import Any

from py_common.config import settings
from py_common.errors import ConflictError, NotFoundError
from py_common.http import ServiceClient
from py_common.pagination import Page, page_slice
from services.charging_service.app.db.repositories.charging import ChargingRepositoryProtocol
from services.charging_service.app.schemas.charging import (
    ChargerCreate,
    ChargerResponse,
    ChargingSessionResponse,
    ReservationCreate,
    ReservationResponse,
    SessionEnd,
    SessionEndResponse,
    SessionStart,
    StationCreate,
    StationResponse,
)


class ChargingService:
    """Application service. Route handlers only translate HTTP to this API."""

    def __init__(
        self,
        repository: ChargingRepositoryProtocol,
        billing_client: ServiceClient | Any | None = None,
        notification_client: ServiceClient | Any | None = None,
    ) -> None:
        self.repo = repository
        self.billing_client = billing_client
        self.notification_client = notification_client
        self._idempotency: dict[str, ChargingSessionResponse] = {}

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

    async def list_stations(self, page: int, size: int) -> Page[StationResponse]:
        return page_slice(await self.repo.list_stations(), page, size)

    async def create_station(self, data: StationCreate) -> StationResponse:
        return await self.repo.create_station(data)

    async def list_chargers(self, page: int, size: int) -> Page[ChargerResponse]:
        return page_slice(await self.repo.list_chargers(), page, size)

    async def create_charger(self, data: ChargerCreate) -> ChargerResponse:
        if not await self.repo.get_station(data.station_id):
            raise NotFoundError("STATION_NOT_FOUND", "Şarj istasyonu bulunamadı")
        return await self.repo.create_charger(data)

    async def reserve(self, data: ReservationCreate, user_id: str) -> ReservationResponse:
        charger = await self.repo.get_charger(data.charger_id)
        if not charger:
            raise NotFoundError("CHARGER_NOT_FOUND", "Charger bulunamadı")
        if data.end_at <= data.start_at:
            raise ConflictError("INVALID_RESERVATION_RANGE", "Bitiş zamanı başlangıçtan sonra olmalıdır")
        if await self.repo.has_reservation_conflict(data.charger_id, data.start_at, data.end_at):
            raise ConflictError("RESERVATION_CONFLICT", "Charger bu zaman aralığında rezerve")
        if await self.repo.has_session_conflict(data.charger_id, data.start_at, data.end_at):
            raise ConflictError("SESSION_CONFLICT", "Charger üzerinde aktif oturum çakışması var")
        return await self.repo.create_reservation(data, user_id)

    async def start(
        self,
        data: SessionStart,
        user_id: str,
        idempotency_key: str | None = None,
    ) -> ChargingSessionResponse:
        if idempotency_key and idempotency_key in self._idempotency:
            return self._idempotency[idempotency_key]
        charger = await self.repo.get_charger(data.charger_id)
        if not charger:
            raise NotFoundError("CHARGER_NOT_FOUND", "Charger bulunamadı")
        if charger.status != "AVAILABLE":
            raise ConflictError("CHARGER_UNAVAILABLE", "Charger kullanılamıyor")

        now = datetime.now(timezone.utc)
        if await self.repo.has_session_conflict(data.charger_id, now, now):
            raise ConflictError("SESSION_CONFLICT", "Charger üzerinde aktif oturum var")
        if data.reservation_id:
            reservation = await self.repo.get_reservation(data.reservation_id)
            if not reservation or reservation.user_id != user_id:
                raise NotFoundError("RESERVATION_NOT_FOUND", "Rezervasyon bulunamadı")
            if reservation.charger_id != data.charger_id or reservation.status != "CONFIRMED":
                raise ConflictError("RESERVATION_INVALID", "Rezervasyon bu charger için kullanılamaz")
            if not reservation.start_at <= now <= reservation.end_at:
                raise ConflictError("RESERVATION_NOT_ACTIVE", "Rezervasyon zaman aralığı dışında")
        elif await self.repo.has_reservation_conflict(data.charger_id, now, now):
            raise ConflictError("RESERVATION_CONFLICT", "Charger üzerinde aktif rezervasyon bulunuyor")

        result = await self.repo.start_session(data, user_id, now)
        if idempotency_key:
            self._idempotency[idempotency_key] = result
        await self._notify(
            user_id,
            "CHARGING_SESSION_STARTED",
            "Şarj oturumu başladı",
            f"Şarj oturumunuz başladı: {result.id}",
        )
        return result

    async def end(self, session_id: str, user_id: str, data: SessionEnd) -> SessionEndResponse:
        item = await self.repo.get_session(session_id)
        if not item or item.user_id != user_id:
            raise NotFoundError("SESSION_NOT_FOUND", "Şarj oturumu bulunamadı")
        if item.status != "ACTIVE":
            raise ConflictError("SESSION_CLOSED", "Şarj oturumu zaten kapalı")

        ended_at = datetime.now(timezone.utc)
        result = await self.repo.end_session(session_id, data, ended_at)
        duration = max(0, int((result.ended_at - result.started_at).total_seconds() // 60))
        fee: float | None = None
        if self.billing_client is not None:
            try:
                response = await self.billing_client.post(
                    "/api/v1/billing/charging-fee/calc",
                    headers={"X-Internal-Token": settings.internal_token} if settings.internal_token else None,
                    json={"session_id": result.id, "kwh_used": data.kwh_used, "quantity": data.kwh_used},
                )
                fee = float(response.json().get("amount", 0))
            except Exception:
                fee = None
        await self._notify(
            user_id,
            "CHARGING_SESSION_ENDED",
            "Şarj oturumu tamamlandı",
            f"Şarj oturumunuz tamamlandı: {result.id}. Kullanım: {data.kwh_used} kWh.",
        )
        return SessionEndResponse(**result.model_dump(), duration_minutes=duration, fee=fee)

    async def active(self, user_id: str) -> list[ChargingSessionResponse]:
        return await self.repo.list_active_sessions(user_id)

    async def close(self) -> None:
        for client in (self.billing_client, self.notification_client):
            if isinstance(client, ServiceClient):
                await client.aclose()
