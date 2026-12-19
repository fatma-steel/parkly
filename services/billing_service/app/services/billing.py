"""Billing business rules and idempotent payment creation."""

from py_common.errors import ConflictError, ForbiddenError, NotFoundError
from py_common.pagination import Page, page_slice
from services.billing_service.app.db.repositories.billing import BillingRepositoryProtocol
from services.billing_service.app.schemas.billing import (
    ChargingFeeRequest,
    FeeResult,
    PaymentCreate,
    PaymentResponse,
    ParkingFeeRequest,
    TariffCreate,
    TariffResponse,
)


class BillingService:
    def __init__(self, repository: BillingRepositoryProtocol) -> None:
        self.repo = repository

    async def list_tariffs(self, page: int, size: int) -> Page[TariffResponse]:
        return page_slice(await self.repo.list_tariffs(), page, size)

    async def create_tariff(self, data: TariffCreate) -> TariffResponse:
        return await self.repo.create_tariff(data)

    async def calculate_parking(self, data: ParkingFeeRequest) -> FeeResult:
        if data.ended_at <= data.started_at:
            raise ConflictError("INVALID_SESSION_RANGE", "Bitiş zamanı başlangıçtan sonra olmalıdır")
        return await self.repo.calculate_parking(data)

    async def calculate_charging(self, data: ChargingFeeRequest) -> FeeResult:
        return await self.repo.calculate_charging(data)

    async def create_payment(self, data: PaymentCreate, user_id: str) -> PaymentResponse:
        return await self.repo.create_payment(data, user_id)

    async def list_my_payments(self, user_id: str) -> list[PaymentResponse]:
        return await self.repo.list_payments(user_id)

    async def get_payment(self, payment_id: str, user_id: str, roles: list[str]) -> PaymentResponse:
        payment = await self.repo.get_payment(payment_id)
        if not payment:
            raise NotFoundError("PAYMENT_NOT_FOUND", "Ödeme bulunamadı")
        if payment.user_id != user_id and not set(roles).intersection({"ADMIN", "OPERATOR"}):
            raise ForbiddenError("PAYMENT_ACCESS_DENIED", "Bu ödemeye erişim yetkiniz yok")
        return payment
