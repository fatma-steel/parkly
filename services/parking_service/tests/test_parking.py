"""HTTP-level tests for parking conflict and session state rules."""

from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from py_common.auth import create_access_token
from services.parking_service.app.api import routes
from services.parking_service.app.db.repositories.parking import InMemoryParkingRepository
from services.parking_service.app.main import app
from services.parking_service.app.services.parking import ParkingService


class FakeBillingResponse:
    def json(self) -> dict[str, float]:
        return {"amount": 50.0}


class FakeBillingClient:
    async def post(self, path: str, **kwargs):
        assert path.endswith("/billing/parking-fee/calc")
        assert kwargs["json"]["quantity"] >= 0
        return FakeBillingResponse()


@pytest.fixture()
def client():
    routes.service = ParkingService(InMemoryParkingRepository(), billing_client=FakeBillingClient())
    with TestClient(app) as test_client:
        yield test_client


def token(user_id: str, roles: list[str] | None = None) -> dict[str, str]:
    access = create_access_token(user_id, roles or ["DRIVER"])
    return {"Authorization": f"Bearer {access}"}


def create_lot_and_spot(client: TestClient) -> str:
    lot = client.post(
        "/api/v1/parking/lots",
        json={"name": "Merkez Otopark", "address": "İstanbul", "capacity": 100},
        headers=token("operator-1", ["OPERATOR"]),
    )
    assert lot.status_code == 200, lot.text
    spot = client.post(
        "/api/v1/parking/spots",
        json={"lot_id": lot.json()["id"], "code": "A-01", "floor": 0, "type": "STANDARD"},
        headers=token("operator-1", ["OPERATOR"]),
    )
    assert spot.status_code == 200, spot.text
    return spot.json()["id"]


def test_overlapping_reservation_returns_409(client: TestClient):
    spot_id = create_lot_and_spot(client)
    headers = token("driver-1")
    start = datetime.now(timezone.utc) + timedelta(hours=1)
    payload = {"spot_id": spot_id, "start_at": start.isoformat(), "end_at": (start + timedelta(hours=1)).isoformat()}

    first = client.post("/api/v1/parking/reservations", json=payload, headers=headers)
    second = client.post("/api/v1/parking/reservations", json=payload, headers=headers)

    assert first.status_code == 200, first.text
    assert second.status_code == 409


def test_start_end_updates_spot_state(client: TestClient):
    spot_id = create_lot_and_spot(client)
    headers = token("driver-1")
    vehicle = client.post(
        "/api/v1/parking/vehicles",
        json={"plate": "34 ABC 123", "type": "CAR"},
        headers=headers,
    )
    assert vehicle.status_code == 200, vehicle.text

    started = client.post(
        "/api/v1/parking/sessions/start",
        json={"spot_id": spot_id, "vehicle_id": vehicle.json()["id"]},
        headers=headers,
    )
    assert started.status_code == 200, started.text
    assert started.json()["status"] == "ACTIVE"

    spots = client.get("/api/v1/parking/spots").json()["items"]
    assert next(item for item in spots if item["id"] == spot_id)["status"] == "OCCUPIED"

    ended = client.post(
        f"/api/v1/parking/sessions/{started.json()['id']}/end",
        headers=headers,
    )
    assert ended.status_code == 200, ended.text
    assert ended.json()["status"] == "ENDED"

    spots = client.get("/api/v1/parking/spots").json()["items"]
    assert next(item for item in spots if item["id"] == spot_id)["status"] == "AVAILABLE"

def test_health(client: TestClient):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_active_sessions_lists_started_session(client: TestClient):
    spot_id = create_lot_and_spot(client)
    headers = token("driver-2")
    vehicle = client.post(
        "/api/v1/parking/vehicles",
        json={"plate": "35 xyz 789", "type": "CAR"},
        headers=headers,
        )
    started = client.post(
        "/api/v1/parking/sessions/start",
        json={"spot_id": spot_id, "vehicle_id": vehicle.json()["id"]},
        headers=headers,
    )

    response = client.get("/api/v1/parking/sessions/active",headers=headers)
    assert response.status_code == 200
    data = response.json()
    sessions = data["items"] if isinstance(data, dict) else data
    assert started.json()["id"] in [s["id"] for s in sessions]