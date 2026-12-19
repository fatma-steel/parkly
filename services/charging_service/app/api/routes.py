"""HTTP endpoints for stations, chargers and charging sessions."""

from fastapi import APIRouter, Depends, Header, Query

from py_common.auth import CurrentUser, get_current_user
from py_common.config import settings
from py_common.http import ServiceClient
from py_common.pagination import Page
from services.charging_service.app.db.repositories.charging import ChargingRepository
from services.charging_service.app.dependencies import operator_user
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
from services.charging_service.app.services.charging import ChargingService

router = APIRouter(prefix="/charging", tags=["charging"])
repository = ChargingRepository()
service = ChargingService(
    repository,
    billing_client=ServiceClient(settings.billing_url),
    notification_client=ServiceClient(settings.notification_url),
)


@router.get("/stations", response_model=Page[StationResponse])
async def stations(page: int = Query(1, ge=1), size: int = Query(20, ge=1, le=100)):
    return await service.list_stations(page, size)


@router.post("/stations", response_model=StationResponse, dependencies=[Depends(operator_user)])
async def create_station(data: StationCreate):
    return await service.create_station(data)


@router.get("/chargers", response_model=Page[ChargerResponse])
async def chargers(page: int = Query(1, ge=1), size: int = Query(20, ge=1, le=100)):
    return await service.list_chargers(page, size)


@router.post("/chargers", response_model=ChargerResponse, dependencies=[Depends(operator_user)])
async def create_charger(data: ChargerCreate):
    return await service.create_charger(data)


@router.post("/reservations", response_model=ReservationResponse)
async def reserve(data: ReservationCreate, user: CurrentUser = Depends(get_current_user)):
    return await service.reserve(data, user.id)


@router.post("/sessions/start", response_model=ChargingSessionResponse)
async def start(
    data: SessionStart,
    user: CurrentUser = Depends(get_current_user),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
):
    return await service.start(data, user.id, idempotency_key)


@router.post("/sessions/{session_id}/end", response_model=SessionEndResponse)
async def end(
    session_id: str,
    data: SessionEnd,
    user: CurrentUser = Depends(get_current_user),
):
    return await service.end(session_id, user.id, data)


@router.get("/sessions/active", response_model=list[ChargingSessionResponse])
async def active(user: CurrentUser = Depends(get_current_user)):
    return await service.active(user.id)
