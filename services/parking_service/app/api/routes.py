"""HTTP routes for the parking service."""

from fastapi import APIRouter, Depends, Header, Query

from py_common.auth import CurrentUser, get_current_user
from py_common.config import settings
from py_common.http import ServiceClient
from py_common.pagination import Page
from services.parking_service.app.db.repositories.parking import ParkingRepository
from services.parking_service.app.dependencies import operator_user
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
from services.parking_service.app.services.parking import ParkingService

router = APIRouter(prefix="/parking", tags=["parking"])
repository = ParkingRepository()
service = ParkingService(
    repository,
    billing_client=ServiceClient(settings.billing_url),
    notification_client=ServiceClient(settings.notification_url),
)


@router.get("/lots", response_model=Page[LotResponse])
async def list_lots(page: int = Query(1, ge=1), size: int = Query(20, ge=1, le=100)):
    return await service.list_lots(page, size)


@router.post("/lots", response_model=LotResponse, dependencies=[Depends(operator_user)])
async def create_lot(data: LotCreate):
    return await service.create_lot(data)


@router.get("/spots", response_model=Page[SpotResponse])
async def list_spots(page: int = Query(1, ge=1), size: int = Query(20, ge=1, le=100)):
    return await service.list_spots(page, size)


@router.post("/spots", response_model=SpotResponse, dependencies=[Depends(operator_user)])
async def create_spot(data: SpotCreate):
    return await service.create_spot(data)


@router.post("/spots/{spot_id}/status", response_model=SpotResponse, dependencies=[Depends(operator_user)])
async def update_spot_status(spot_id: str, data: SpotStatusUpdate):
    return await service.update_spot_status(spot_id, data)


@router.get("/vehicles", response_model=list[VehicleResponse])
async def list_vehicles(user: CurrentUser = Depends(get_current_user)):
    return await service.list_vehicles(user.id)


@router.post("/vehicles", response_model=VehicleResponse)
async def create_vehicle(data: VehicleCreate, user: CurrentUser = Depends(get_current_user)):
    return await service.create_vehicle(data, user.id)


@router.post("/reservations", response_model=ReservationResponse)
async def create_reservation(data: ReservationCreate, user: CurrentUser = Depends(get_current_user)):
    return await service.reserve(data, user.id)


@router.get("/reservations/me", response_model=list[ReservationResponse])
async def reservations_me(user: CurrentUser = Depends(get_current_user)):
    return await service.reservations_me(user.id)


@router.delete("/reservations/{reservation_id}", response_model=ReservationResponse)
async def cancel_reservation(reservation_id: str, user: CurrentUser = Depends(get_current_user)):
    return await service.cancel_reservation(reservation_id, user.id)


@router.post("/sessions/start", response_model=ParkingSessionResponse)
async def start_session(
    data: SessionStart,
    user: CurrentUser = Depends(get_current_user),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
):
    return await service.start_session(data, user.id, idempotency_key)


@router.post("/sessions/{session_id}/end", response_model=SessionEndResponse)
async def end_session(session_id: str, user: CurrentUser = Depends(get_current_user)):
    return await service.end_session(session_id, user.id)


@router.get("/sessions/active", response_model=list[ParkingSessionResponse])
async def active_sessions(user: CurrentUser = Depends(get_current_user)):
    return await service.active_sessions(user.id)
