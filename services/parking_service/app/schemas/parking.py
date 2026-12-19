"""Request and response schemas for parking APIs."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


SpotStatus = Literal["AVAILABLE", "OCCUPIED", "OUT_OF_SERVICE"]
ReservationStatus = Literal["PENDING", "CONFIRMED", "CANCELLED", "COMPLETED", "EXPIRED"]
SessionStatus = Literal["ACTIVE", "ENDED", "CANCELLED"]


class VehicleCreate(BaseModel):
    plate: str = Field(min_length=2, max_length=30)
    type: str = Field(min_length=2, max_length=30)

    @field_validator("plate")
    @classmethod
    def normalize_plate(cls, value: str) -> str:
        return " ".join(value.upper().split())


class VehicleResponse(VehicleCreate):
    model_config = ConfigDict(from_attributes=True)
    id: str
    owner_id: str


class LotCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    address: str = Field(min_length=2, max_length=300)
    capacity: int = Field(gt=0)


class LotResponse(LotCreate):
    model_config = ConfigDict(from_attributes=True)
    id: str


class SpotCreate(BaseModel):
    lot_id: str
    code: str = Field(min_length=1, max_length=50)
    floor: int = Field(default=0, ge=-100, le=100)
    type: str = Field(default="STANDARD", min_length=2, max_length=30)


class SpotStatusUpdate(BaseModel):
    status: SpotStatus


class SpotResponse(SpotCreate):
    model_config = ConfigDict(from_attributes=True)
    id: str
    status: SpotStatus


class ReservationCreate(BaseModel):
    spot_id: str
    start_at: datetime
    end_at: datetime


class ReservationResponse(ReservationCreate):
    model_config = ConfigDict(from_attributes=True)
    id: str
    user_id: str
    status: ReservationStatus


class SessionStart(BaseModel):
    spot_id: str
    vehicle_id: str
    reservation_id: str | None = None


class ParkingSessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    spot_id: str
    vehicle_id: str
    user_id: str
    reservation_id: str | None = None
    started_at: datetime
    ended_at: datetime | None = None
    status: SessionStatus


class SessionEndResponse(ParkingSessionResponse):
    duration_minutes: int
    fee: float | None = None


# Backward-compatible names used by the first skeleton release.
Lot = LotResponse
Spot = SpotResponse
Reservation = ReservationResponse
ParkingSession = ParkingSessionResponse
