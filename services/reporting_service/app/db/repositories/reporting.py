"""Read-only SQLAlchemy repository for reporting views."""

from datetime import date
from typing import Protocol

from sqlalchemy import text

from py_common.db import SessionFactory
from services.reporting_service.app.schemas.reporting import (
    ActiveSession,
    ChargingUsage,
    DailyRevenue,
    OccupancyReport,
    ReportType,
)


class ReportingRepositoryProtocol(Protocol):
    async def daily_revenue(
        self, from_date: date, to_date: date, report_type: ReportType | None = None
    ) -> list[DailyRevenue]: ...
    async def occupancy(self, lot_id: str | None = None) -> list[OccupancyReport]: ...
    async def charging_usage(self, station_id: str | None = None) -> list[ChargingUsage]: ...
    async def active_sessions(self) -> list[ActiveSession]: ...


class ReportingRepository:
    """Repository whose SQL statements are SELECT-only against reporting views."""

    async def daily_revenue(
        self, from_date: date, to_date: date, report_type: ReportType | None = None
    ) -> list[DailyRevenue]:
        statement = text(
            "SELECT day, session_type, revenue, currency, payment_count "
            "FROM reporting.daily_revenue "
            "WHERE day BETWEEN :from_date AND :to_date "
            "AND (:report_type IS NULL OR session_type = :report_type) "
            "ORDER BY day, session_type"
        )
        async with SessionFactory() as session:
            rows = (await session.execute(
                statement,
                {"from_date": from_date, "to_date": to_date, "report_type": report_type},
            )).mappings().all()
        return [DailyRevenue(**dict(row)) for row in rows]

    async def occupancy(self, lot_id: str | None = None) -> list[OccupancyReport]:
        statement = text(
            "SELECT lot_id, name, capacity, occupied, available, occupancy_rate "
            "FROM reporting.parking_occupancy "
            "WHERE (:lot_id IS NULL OR lot_id = :lot_id) "
            "ORDER BY name"
        )
        async with SessionFactory() as session:
            rows = (await session.execute(statement, {"lot_id": lot_id})).mappings().all()
        return [OccupancyReport(**dict(row)) for row in rows]

    async def charging_usage(self, station_id: str | None = None) -> list[ChargingUsage]:
        statement = text(
            "SELECT station_id, sessions, energy_kwh, revenue "
            "FROM reporting.charging_usage "
            "WHERE (:station_id IS NULL OR station_id = :station_id) "
            "ORDER BY station_id"
        )
        async with SessionFactory() as session:
            rows = (await session.execute(statement, {"station_id": station_id})).mappings().all()
        return [ChargingUsage(**dict(row)) for row in rows]

    async def active_sessions(self) -> list[ActiveSession]:
        statement = text(
            "SELECT session_type, id, resource_id, vehicle_id, user_id, reservation_id, "
            "started_at, ended_at, status, kwh_used "
            "FROM reporting.active_sessions ORDER BY started_at"
        )
        async with SessionFactory() as session:
            rows = (await session.execute(statement)).mappings().all()
        return [ActiveSession(**dict(row)) for row in rows]


class InMemoryReportingRepository:
    """Small SELECT-like adapter for endpoint tests."""

    def __init__(self) -> None:
        self.daily_rows: list[DailyRevenue] = []
        self.occupancy_rows: list[OccupancyReport] = []
        self.charging_rows: list[ChargingUsage] = []
        self.active_rows: list[ActiveSession] = []

    async def daily_revenue(
        self, from_date: date, to_date: date, report_type: ReportType | None = None
    ) -> list[DailyRevenue]:
        return [
            row
            for row in self.daily_rows
            if from_date <= row.day <= to_date
            and (report_type is None or row.session_type == report_type)
        ]

    async def occupancy(self, lot_id: str | None = None) -> list[OccupancyReport]:
        return [row for row in self.occupancy_rows if lot_id is None or row.lot_id == lot_id]

    async def charging_usage(self, station_id: str | None = None) -> list[ChargingUsage]:
        return [row for row in self.charging_rows if station_id is None or row.station_id == station_id]

    async def active_sessions(self) -> list[ActiveSession]:
        return list(self.active_rows)
