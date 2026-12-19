"""Reporting role, date-range and filter tests."""

from datetime import date, datetime, timezone

import pytest
from fastapi.testclient import TestClient

from py_common.auth import create_access_token
from services.reporting_service.app.api import routes
from services.reporting_service.app.db.repositories.reporting import InMemoryReportingRepository
from services.reporting_service.app.main import app
from services.reporting_service.app.schemas.reporting import (
    ActiveSession,
    ChargingUsage,
    DailyRevenue,
    OccupancyReport,
)
from services.reporting_service.app.services.reporting import ReportingService


@pytest.fixture()
def client():
    repository = InMemoryReportingRepository()
    repository.daily_rows = [
        DailyRevenue(day=date(2026, 1, 10), session_type="PARKING", revenue=120, payment_count=2),
        DailyRevenue(day=date(2026, 1, 11), session_type="CHARGING", revenue=80, payment_count=1),
    ]
    repository.occupancy_rows = [
        OccupancyReport(lot_id="lot-1", name="Merkez", capacity=100, occupied=40, available=60, occupancy_rate=0.4)
    ]
    repository.charging_rows = [
        ChargingUsage(station_id="station-1", sessions=3, energy_kwh=42.5, revenue=0)
    ]
    repository.active_rows = [
        ActiveSession(
            session_type="PARKING",
            id="session-1",
            resource_id="spot-1",
            vehicle_id="vehicle-1",
            user_id="driver-1",
            started_at=datetime.now(timezone.utc),
            status="ACTIVE",
        )
    ]
    routes.service = ReportingService(repository)
    with TestClient(app) as test_client:
        yield test_client


def token(user_id: str, roles: list[str]) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user_id, roles)}"}


def test_only_operator_and_admin_can_read_reports(client: TestClient):
    denied = client.get(
        "/api/v1/reports/daily-revenue?from=2026-01-01&to=2026-01-31",
        headers=token("driver-1", ["DRIVER"]),
    )
    allowed = client.get(
        "/api/v1/reports/daily-revenue?from=2026-01-01&to=2026-01-31&type=PARKING",
        headers=token("operator-1", ["OPERATOR"]),
    )
    assert denied.status_code == 403
    assert allowed.status_code == 200
    assert len(allowed.json()) == 1
    assert allowed.json()[0]["session_type"] == "PARKING"


def test_date_range_is_validated(client: TestClient):
    response = client.get(
        "/api/v1/reports/daily-revenue?from=2026-02-01&to=2026-01-01",
        headers=token("operator-1", ["OPERATOR"]),
    )
    assert response.status_code == 422


def test_other_report_filters(client: TestClient):
    occupancy = client.get(
        "/api/v1/reports/occupancy?lot_id=lot-1",
        headers=token("admin-1", ["ADMIN"]),
    )
    usage = client.get(
        "/api/v1/reports/charging-usage?station_id=station-1",
        headers=token("admin-1", ["ADMIN"]),
    )
    active = client.get(
        "/api/v1/reports/active-sessions",
        headers=token("admin-1", ["ADMIN"]),
    )
    assert occupancy.status_code == usage.status_code == active.status_code == 200
    assert occupancy.json()[0]["occupancy_rate"] == 0.4
    assert usage.json()[0]["energy_kwh"] == 42.5
    assert active.json()[0]["session_type"] == "PARKING"

def test_health(client: TestClient):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"