"""Reporting business rules and query validation."""

from datetime import date, timedelta

from py_common.errors import ValidationAppError
from services.reporting_service.app.db.repositories.reporting import ReportingRepositoryProtocol
from services.reporting_service.app.schemas.reporting import (
    ActiveSession,
    ChargingUsage,
    DailyRevenue,
    OccupancyReport,
    ReportType,
)


class ReportingService:
    def __init__(self, repository: ReportingRepositoryProtocol) -> None:
        self.repo = repository

    async def daily_revenue(
        self,
        from_date: date | None,
        to_date: date | None,
        report_type: ReportType | None = None,
    ) -> list[DailyRevenue]:
        end = to_date or date.today()
        start = from_date or end - timedelta(days=30)
        if start > end:
            raise ValidationAppError("INVALID_DATE_RANGE", "from tarihi to tarihinden sonra olamaz")
        return await self.repo.daily_revenue(start, end, report_type)

    async def occupancy(self, lot_id: str | None = None) -> list[OccupancyReport]:
        return await self.repo.occupancy(lot_id)

    async def charging_usage(self, station_id: str | None = None) -> list[ChargingUsage]:
        return await self.repo.charging_usage(station_id)

    async def active_sessions(self) -> list[ActiveSession]:
        return await self.repo.active_sessions()
