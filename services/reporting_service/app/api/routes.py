"""Read-only reporting endpoints."""

from datetime import date

from fastapi import APIRouter, Depends, Query

from services.reporting_service.app.db.repositories.reporting import ReportingRepository
from services.reporting_service.app.dependencies import operator_user
from services.reporting_service.app.schemas.reporting import (
    ActiveSession,
    ChargingUsage,
    DailyRevenue,
    OccupancyReport,
    ReportType,
)
from services.reporting_service.app.services.reporting import ReportingService

router = APIRouter(prefix="/reports", tags=["reports"])
repository = ReportingRepository()
service = ReportingService(repository)


@router.get("/daily-revenue", response_model=list[DailyRevenue], dependencies=[Depends(operator_user)])
async def daily_revenue(
    from_date: date | None = Query(default=None, alias="from"),
    to_date: date | None = Query(default=None, alias="to"),
    report_type: ReportType | None = Query(default=None, alias="type"),
):
    return await service.daily_revenue(from_date, to_date, report_type)


@router.get("/occupancy", response_model=list[OccupancyReport], dependencies=[Depends(operator_user)])
async def occupancy(lot_id: str | None = Query(default=None)):
    return await service.occupancy(lot_id)


@router.get("/charging-usage", response_model=list[ChargingUsage], dependencies=[Depends(operator_user)])
async def charging_usage(station_id: str | None = Query(default=None)):
    return await service.charging_usage(station_id)


@router.get("/active-sessions", response_model=list[ActiveSession], dependencies=[Depends(operator_user)])
async def active_sessions():
    return await service.active_sessions()
