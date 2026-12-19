"""Read-only reporting response models."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


ReportType = Literal["PARKING", "CHARGING"]


class DailyRevenue(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    day: date
    session_type: ReportType | None = None
    revenue: float
    currency: str = "TRY"
    payment_count: int = 0


class OccupancyReport(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    lot_id: str | None = None
    name: str | None = None
    capacity: int = 0
    occupied: int
    available: int
    occupancy_rate: float


class ChargingUsage(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    station_id: str | None = None
    sessions: int
    energy_kwh: float
    revenue: float


class ActiveSession(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    session_type: ReportType
    id: str
    resource_id: str
    vehicle_id: str
    user_id: str
    reservation_id: str | None = None
    started_at: datetime
    ended_at: datetime | None = None
    status: str
    kwh_used: float | None = None
