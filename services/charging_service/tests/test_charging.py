"""Charging conflict and kWh session lifecycle tests."""

from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from py_common.auth import create_access_token
from services.charging_service.app.api import routes
from services.charging_service.app.db.repositories.charging import InMemoryChargingRepository
from services.charging_service.app.main import app
from services.charging_service.app.services.charging import ChargingService


class FakeBillingResponse:
    def json(self) -> dict[str, float]:
        return {"amount": 68.0}


class FakeBillingClient:
    async def post(self, path: str, **kwargs):
        assert path.endswith("/billing/charging-fee/calc")
        assert kwargs["json"]["quantity"] >= 0
        return FakeBillingResponse()


@pytest.fixture()
def client():
    routes.service = ChargingService(InMemoryChargingRepository(), billing_client=FakeBillingClient())
    with TestClient(app) as test_client:
        yield test_client


def token(user_id: str, roles: list[str] | None = None) -> dict[str, str]:
    access = create_access_token(user_id, roles or ["DRIVER"])
    return {"Authorization": f"Bearer {access}"}


def create_station_and_charger(client: TestClient) -> str:
    station = client.post(
        "/api/v1/charging/stations",
        json={"name": "Merkez İstasyon", "address": "İstanbul", "lot_id": None},
        headers=token("operator-1", ["OPERATOR"]),
    )
    assert station.status_code == 200, station.text
    charger = client.post(
        "/api/v1/charging/chargers",
        json={
            "station_id": station.json()["id"],
            "code": "CH-01",
            "power_kw": 22,
            "connector_type": "TYPE2",
        },
        headers=token("operator-1", ["OPERATOR"]),
    )
    assert charger.status_code == 200, charger.text
    return charger.json()["id"]


def test_overlapping_reservation_returns_409(client: TestClient):
    charger_id = create_station_and_charger(client)
    headers = token("driver-1")
    start = datetime.now(timezone.utc) + timedelta(hours=1)
    payload = {
        "charger_id": charger_id,
        "start_at": start.isoformat(),
        "end_at": (start + timedelta(hours=1)).isoformat(),
    }

    first = client.post("/api/v1/charging/reservations", json=payload, headers=headers)
    second = client.post("/api/v1/charging/reservations", json=payload, headers=headers)

    assert first.status_code == 200, first.text
    assert second.status_code == 409


def test_start_end_uses_kwh_and_releases_charger(client: TestClient):
    charger_id = create_station_and_charger(client)
    headers = token("driver-1")
    started = client.post(
        "/api/v1/charging/sessions/start",
        json={"charger_id": charger_id, "vehicle_id": "vehicle-1"},
        headers=headers,
    )
    assert started.status_code == 200, started.text
    assert started.json()["status"] == "ACTIVE"

    ended = client.post(
        f"/api/v1/charging/sessions/{started.json()['id']}/end",
        json={"kwh_used": 12.75},
        headers=headers,
    )
    assert ended.status_code == 200, ended.text
    assert ended.json()["status"] == "ENDED"
    assert ended.json()["kwh_used"] == 12.75
    assert ended.json()["fee"] == 68.0

    chargers = client.get("/api/v1/charging/chargers").json()["items"]
    assert next(item for item in chargers if item["id"] == charger_id)["status"] == "AVAILABLE"

def test_health(client: TestClient):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_active_sessions_lists_started_session(client: TestClient):
    charger_id = create_station_and_charger(client)
    headers = token("driver-2")
    started = client.post(
        "/api/v1/charging/sessions/start",
        json={"charger_id": charger_id, "vehicle_id": "vehicle-2"},
        headers=headers,
        )

    response = client.get("/api/v1/charging/sessions/active", headers=headers)
    assert response.status_code == 200
    data = response.json()
    sessions = data["items"] if isinstance(data, dict) else data
    assert started.json()["id"] in [s["id"] for s in sessions]