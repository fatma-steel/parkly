"""Billing and tariff HTTP routes."""

from fastapi import APIRouter, Depends, Query

from py_common.auth import CurrentUser, get_current_user
from py_common.pagination import Page
from services.billing_service.app.db.repositories.billing import BillingRepository
from services.billing_service.app.dependencies import operator_user, require_internal_token
from services.billing_service.app.schemas.billing import (
    ChargingFeeRequest,
    FeeResult,
    PaymentCreate,
    PaymentResponse,
    ParkingFeeRequest,
    TariffCreate,
    TariffResponse,
)
from services.billing_service.app.services.billing import BillingService

router = APIRouter(prefix="/billing", tags=["billing"])
repository = BillingRepository()
service = BillingService(repository)


@router.get("/tariffs", response_model=Page[TariffResponse])
async def tariffs(page: int = Query(1, ge=1), size: int = Query(20, ge=1, le=100)):
    return await service.list_tariffs(page, size)


@router.post("/tariffs", response_model=TariffResponse, dependencies=[Depends(operator_user)])
async def create_tariff(data: TariffCreate):
    return await service.create_tariff(data)


@router.post(
    "/parking-fee/calc",
    response_model=FeeResult,
    dependencies=[Depends(require_internal_token)],
)
async def parking_fee(data: ParkingFeeRequest):
    return await service.calculate_parking(data)


@router.post(
    "/charging-fee/calc",
    response_model=FeeResult,
    dependencies=[Depends(require_internal_token)],
)
async def charging_fee(data: ChargingFeeRequest):
    return await service.calculate_charging(data)


@router.post("/payments", response_model=PaymentResponse)
async def payment(data: PaymentCreate, user: CurrentUser = Depends(get_current_user)):
    return await service.create_payment(data, user.id)


@router.get("/payments/me", response_model=list[PaymentResponse])
async def my_payments(user: CurrentUser = Depends(get_current_user)):
    return await service.list_my_payments(user.id)


@router.get("/payments/{payment_id}", response_model=PaymentResponse)
async def payment_detail(payment_id: str, user: CurrentUser = Depends(get_current_user)):
    return await service.get_payment(payment_id, user.id, user.roles)
