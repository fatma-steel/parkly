"""Request and response models for charging APIs."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


ChargerStatus = Literal["AVAILABLE", "CHARGING", "OUT_OF_SERVICE", "FAULT"]
ReservationStatus = Literal["PENDING", "CONFIRMED", "CANCELLED", "COMPLETED", "EXPIRED"]
SessionStatus = Literal["ACTIVE", "ENDED", "CANCELLED"]


class StationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    address: str = Field(min_length=2, max_length=300)
    lot_id: str | None = None


class StationResponse(StationCreate):
    model_config = ConfigDict(from_attributes=True)
    id: str


class ChargerCreate(BaseModel):
    station_id: str
    code: str = Field(min_length=1, max_length=50)
    power_kw: float = Field(gt=0)
    connector_type: str = Field(min_length=2, max_length=30)


class ChargerResponse(ChargerCreate):
    model_config = ConfigDict(from_attributes=True)
    id: str
    status: ChargerStatus


class ReservationCreate(BaseModel):
    charger_id: str
    start_at: datetime
    end_at: datetime


class ReservationResponse(ReservationCreate):
    model_config = ConfigDict(from_attributes=True)
    id: str
    user_id: str
    status: ReservationStatus


class SessionStart(BaseModel):
    charger_id: str
    vehicle_id: str
    reservation_id: str | None = None


class SessionEnd(BaseModel):
    kwh_used: float = Field(ge=0)


class ChargingSessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    charger_id: str
    vehicle_id: str
    user_id: str
    reservation_id: str | None = None
    started_at: datetime
    ended_at: datetime | None = None
    kwh_used: float
    status: SessionStatus


class SessionEndResponse(ChargingSessionResponse):
    duration_minutes: int
    fee: float | None = None


# Backward-compatible names used by the initial service skeleton.
Station = StationResponse
Charger = ChargerResponse
ChargingReservation = ReservationResponse
ChargingSessionStart = SessionStart
ChargingSession = ChargingSessionResponse
