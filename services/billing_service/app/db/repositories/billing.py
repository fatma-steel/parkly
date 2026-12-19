"""Persistence adapters for the billing bounded context."""

from datetime import datetime, timezone
from typing import Protocol
from uuid import uuid4

from sqlalchemy import select, text

from py_common.db import SessionFactory
from py_common.errors import ConflictError, NotFoundError
from services.billing_service.app.db.models import Invoice, Payment, Tariff
from services.billing_service.app.schemas.billing import (
    ChargingFeeRequest,
    FeeResult,
    InvoiceResponse,
    ParkingFeeRequest,
    PaymentCreate,
    PaymentResponse,
    TariffCreate,
    TariffResponse,
)


class BillingRepositoryProtocol(Protocol):
    async def list_tariffs(self) -> list[TariffResponse]: ...
    async def create_tariff(self, data: TariffCreate) -> TariffResponse: ...
    async def get_tariff(self, tariff_id: str) -> TariffResponse | None: ...
    async def calculate_parking(self, data: ParkingFeeRequest) -> FeeResult: ...
    async def calculate_charging(self, data: ChargingFeeRequest) -> FeeResult: ...
    async def create_payment(self, data: PaymentCreate, user_id: str) -> PaymentResponse: ...
    async def list_payments(self, user_id: str) -> list[PaymentResponse]: ...
    async def get_payment(self, payment_id: str) -> PaymentResponse | None: ...
    async def get_invoice(self, payment_id: str) -> InvoiceResponse | None: ...


class BillingRepository:
    """Async SQLAlchemy repository. No cross-schema foreign keys are used."""

    @staticmethod
    def _tariff(item: Tariff) -> TariffResponse:
        return TariffResponse.model_validate(item)

    @staticmethod
    def _payment(item: Payment) -> PaymentResponse:
        return PaymentResponse.model_validate(item)

    @staticmethod
    def _invoice(item: Invoice) -> InvoiceResponse:
        return InvoiceResponse.model_validate(item)

    async def list_tariffs(self) -> list[TariffResponse]:
        async with SessionFactory() as session:
            rows = (await session.scalars(select(Tariff).order_by(Tariff.type, Tariff.valid_from.desc()))).all()
            return [self._tariff(row) for row in rows]

    async def create_tariff(self, data: TariffCreate) -> TariffResponse:
        if data.valid_to <= data.valid_from:
            raise ConflictError("INVALID_TARIFF_RANGE", "Tarife bitişi başlangıçtan sonra olmalıdır")
        async with SessionFactory() as session:
            existing = await session.scalar(select(Tariff.id).where(Tariff.code == data.code))
            if existing:
                raise ConflictError("TARIFF_CODE_EXISTS", "Tarife kodu zaten kayıtlı")
            item = Tariff(id=str(uuid4()), **data.model_dump())
            session.add(item)
            await session.commit()
            return self._tariff(item)

    async def get_tariff(self, tariff_id: str) -> TariffResponse | None:
        async with SessionFactory() as session:
            item = await session.get(Tariff, tariff_id)
            return self._tariff(item) if item else None

    async def calculate_parking(self, data: ParkingFeeRequest) -> FeeResult:
        async with SessionFactory() as session:
            tariff = (
                await session.execute(
                    text(
                        "SELECT id, currency FROM billing.tariffs "
                        "WHERE id = COALESCE(:tariff_id, billing.fn_active_tariff('PARKING', :at_time)) "
                        "AND type = 'PARKING'"
                    ),
                    {
                        "tariff_id": data.tariff_id,
                        "at_time": data.started_at,
                    },
                )
            ).first()
            if tariff is None:
                raise NotFoundError("TARIFF_NOT_FOUND", "Geçerli parking tarifesi bulunamadı")
            amount = await session.scalar(
                text(
                    "SELECT billing.sp_calculate_parking_fee(:started_at, :ended_at, :tariff_id)"
                ),
                {
                    "started_at": data.started_at,
                    "ended_at": data.ended_at,
                    "tariff_id": tariff[0],
                },
            )
            return FeeResult(
                session_id=data.session_id,
                amount=float(amount or 0),
                currency=tariff[1],
                tariff_id=str(tariff[0]),
            )

    async def calculate_charging(self, data: ChargingFeeRequest) -> FeeResult:
        async with SessionFactory() as session:
            tariff = (
                await session.execute(
                    text(
                        "SELECT id, currency FROM billing.tariffs "
                        "WHERE id = COALESCE(:tariff_id, billing.fn_active_tariff('CHARGING', :at_time)) "
                        "AND type = 'CHARGING'"
                    ),
                    {
                        "tariff_id": data.tariff_id,
                        "at_time": datetime.now(timezone.utc),
                    },
                )
            ).first()
            if tariff is None:
                raise NotFoundError("TARIFF_NOT_FOUND", "Geçerli charging tarifesi bulunamadı")
            amount = await session.scalar(
                text(
                    "SELECT billing.sp_calculate_charging_fee(:kwh_used, :tariff_id, :at_time)"
                ),
                {
                    "kwh_used": data.kwh_used,
                    "tariff_id": tariff[0],
                    "at_time": datetime.now(timezone.utc),
                },
            )
            return FeeResult(
                session_id=data.session_id,
                amount=float(amount or 0),
                currency=tariff[1],
                tariff_id=str(tariff[0]),
            )

    async def create_payment(self, data: PaymentCreate, user_id: str) -> PaymentResponse:
        async with SessionFactory() as session:
            duplicate = await session.scalar(
                select(Payment).where(
                    Payment.session_type == data.session_type,
                    Payment.session_id == data.session_id,
                )
            )
            if duplicate:
                raise ConflictError("PAYMENT_EXISTS", "Bu session için ödeme zaten oluşturulmuş")
            now = datetime.now(timezone.utc)
            item = Payment(
                id=str(uuid4()),
                user_id=user_id,
                status="PAID",
                paid_at=now,
                **data.model_dump(),
            )
            session.add(item)
            await session.flush()
            invoice = Invoice(
                id=str(uuid4()),
                payment_id=item.id,
                number=f"INV-{now:%Y%m%d}-{uuid4().hex[:10].upper()}",
                issued_at=now,
            )
            session.add(invoice)
            await session.commit()
            return self._payment(item)

    async def list_payments(self, user_id: str) -> list[PaymentResponse]:
        async with SessionFactory() as session:
            rows = (
                await session.scalars(
                    select(Payment).where(Payment.user_id == user_id).order_by(Payment.paid_at.desc())
                )
            ).all()
            return [self._payment(row) for row in rows]

    async def get_payment(self, payment_id: str) -> PaymentResponse | None:
        async with SessionFactory() as session:
            item = await session.get(Payment, payment_id)
            return self._payment(item) if item else None

    async def get_invoice(self, payment_id: str) -> InvoiceResponse | None:
        async with SessionFactory() as session:
            item = await session.scalar(select(Invoice).where(Invoice.payment_id == payment_id))
            return self._invoice(item) if item else None


class InMemoryBillingRepository:
    """Deterministic billing repository for unit tests."""

    def __init__(self) -> None:
        self.tariffs: dict[str, TariffResponse] = {}
        self.payments: dict[str, PaymentResponse] = {}
        self.invoices: dict[str, InvoiceResponse] = {}

    async def list_tariffs(self) -> list[TariffResponse]:
        return list(self.tariffs.values())

    async def create_tariff(self, data: TariffCreate) -> TariffResponse:
        if data.valid_to <= data.valid_from:
            raise ConflictError("INVALID_TARIFF_RANGE", "Tarife bitişi başlangıçtan sonra olmalıdır")
        if any(item.code == data.code for item in self.tariffs.values()):
            raise ConflictError("TARIFF_CODE_EXISTS", "Tarife kodu zaten kayıtlı")
        item = TariffResponse(id=str(uuid4()), **data.model_dump())
        self.tariffs[item.id] = item
        return item

    async def get_tariff(self, tariff_id: str) -> TariffResponse | None:
        return self.tariffs.get(tariff_id)

    def _active(self, tariff_type: str, at_time: datetime) -> TariffResponse | None:
        matches = [
            tariff
            for tariff in self.tariffs.values()
            if tariff.type == tariff_type
            and tariff.valid_from <= at_time < tariff.valid_to
        ]
        return max(matches, key=lambda tariff: tariff.valid_from) if matches else None

    async def calculate_parking(self, data: ParkingFeeRequest) -> FeeResult:
        tariff = await self.get_tariff(data.tariff_id) if data.tariff_id else self._active("PARKING", data.started_at)
        if not tariff or tariff.type != "PARKING":
            raise NotFoundError("TARIFF_NOT_FOUND", "Geçerli parking tarifesi bulunamadı")
        minutes = max(0, (data.ended_at - data.started_at).total_seconds() / 60)
        return FeeResult(
            session_id=data.session_id,
            amount=round(minutes * tariff.price_per_minute, 2),
            currency=tariff.currency,
            tariff_id=tariff.id,
        )

    async def calculate_charging(self, data: ChargingFeeRequest) -> FeeResult:
        tariff = await self.get_tariff(data.tariff_id) if data.tariff_id else self._active("CHARGING", datetime.now(timezone.utc))
        if not tariff or tariff.type != "CHARGING":
            raise NotFoundError("TARIFF_NOT_FOUND", "Geçerli charging tarifesi bulunamadı")
        return FeeResult(
            session_id=data.session_id,
            amount=round(data.kwh_used * tariff.price_per_kwh, 2),
            currency=tariff.currency,
            tariff_id=tariff.id,
        )

    async def create_payment(self, data: PaymentCreate, user_id: str) -> PaymentResponse:
        if any(
            item.session_type == data.session_type and item.session_id == data.session_id
            for item in self.payments.values()
        ):
            raise ConflictError("PAYMENT_EXISTS", "Bu session için ödeme zaten oluşturulmuş")
        now = datetime.now(timezone.utc)
        item = PaymentResponse(
            id=str(uuid4()),
            user_id=user_id,
            status="PAID",
            paid_at=now,
            **data.model_dump(),
        )
        self.payments[item.id] = item
        invoice = InvoiceResponse(
            id=str(uuid4()),
            payment_id=item.id,
            number=f"INV-{now:%Y%m%d}-{uuid4().hex[:10].upper()}",
            issued_at=now,
        )
        self.invoices[item.id] = invoice
        return item

    async def list_payments(self, user_id: str) -> list[PaymentResponse]:
        return [item for item in self.payments.values() if item.user_id == user_id]

    async def get_payment(self, payment_id: str) -> PaymentResponse | None:
        return self.payments.get(payment_id)

    async def get_invoice(self, payment_id: str) -> InvoiceResponse | None:
        return self.invoices.get(payment_id)
