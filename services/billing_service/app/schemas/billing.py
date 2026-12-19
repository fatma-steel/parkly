"""Pydantic request and response models for billing."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


TariffType = Literal["PARKING", "CHARGING"]
SessionType = Literal["PARKING", "CHARGING"]
PaymentStatus = Literal["PENDING", "PAID", "FAILED", "REFUNDED", "CANCELLED"]


class TariffCreate(BaseModel):
    code: str = Field(min_length=2, max_length=60)
    type: TariffType
    price_per_minute: float = Field(default=0, ge=0)
    price_per_kwh: float = Field(default=0, ge=0)
    currency: str = Field(default="TRY", min_length=3, max_length=3)
    valid_from: datetime
    valid_to: datetime

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        return value.upper()


class TariffResponse(TariffCreate):
    model_config = ConfigDict(from_attributes=True)
    id: str


class ParkingFeeRequest(BaseModel):
    session_id: str
    started_at: datetime
    ended_at: datetime
    tariff_id: str | None = None


class ChargingFeeRequest(BaseModel):
    session_id: str
    kwh_used: float = Field(ge=0)
    tariff_id: str | None = None


class FeeResult(BaseModel):
    session_id: str
    amount: float = Field(ge=0)
    currency: str
    tariff_id: str


class PaymentCreate(BaseModel):
    session_type: SessionType
    session_id: str
    amount: float = Field(ge=0)
    currency: str = Field(default="TRY", min_length=3, max_length=3)

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        return value.upper()


class PaymentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    user_id: str
    session_type: SessionType
    session_id: str
    amount: float
    currency: str
    status: PaymentStatus
    paid_at: datetime | None = None


class InvoiceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    payment_id: str
    number: str
    issued_at: datetime


# Compatibility names from the initial skeleton.
Tariff = TariffResponse
Payment = PaymentResponse
FeeCalculation = ParkingFeeRequest
