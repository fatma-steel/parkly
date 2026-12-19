"""Billing tariff calculation and payment idempotency tests."""

from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from py_common.auth import create_access_token
from py_common.config import settings
from services.billing_service.app.api import routes
from services.billing_service.app.db.repositories.billing import InMemoryBillingRepository
from services.billing_service.app.main import app
from services.billing_service.app.services.billing import BillingService


@pytest.fixture()
def client():
    routes.service = BillingService(InMemoryBillingRepository())
    with TestClient(app) as test_client:
        yield test_client


def token(user_id: str, roles: list[str] | None = None) -> dict[str, str]:
    access = create_access_token(user_id, roles or ["DRIVER"])
    return {"Authorization": f"Bearer {access}"}


def test_tariff_slice_is_used_for_parking_fee(client: TestClient):
    now = datetime.now(timezone.utc)
    tariff = client.post(
        "/api/v1/billing/tariffs",
        json={
            "code": "PARKING_DAY",
            "type": "PARKING",
            "price_per_minute": 2.5,
            "price_per_kwh": 0,
            "currency": "TRY",
            "valid_from": (now - timedelta(hours=1)).isoformat(),
            "valid_to": (now + timedelta(days=1)).isoformat(),
        },
        headers=token("operator-1", ["OPERATOR"]),
    )
    assert tariff.status_code == 200, tariff.text

    result = client.post(
        "/api/v1/billing/parking-fee/calc",
        json={
            "session_id": "parking-session-1",
            "started_at": now.isoformat(),
            "ended_at": (now + timedelta(minutes=30)).isoformat(),
        },
        headers={"X-Internal-Token": settings.internal_token} if settings.internal_token else None,
    )
    assert result.status_code == 200, result.text
    assert result.json()["amount"] == 75.0
    assert result.json()["tariff_id"] == tariff.json()["id"]


def test_second_payment_for_same_session_returns_409(client: TestClient):
    payload = {
        "session_type": "CHARGING",
        "session_id": "charging-session-1",
        "amount": 125.50,
        "currency": "TRY",
    }
    first = client.post("/api/v1/billing/payments", json=payload, headers=token("driver-1"))
    second = client.post("/api/v1/billing/payments", json=payload, headers=token("driver-1"))

    assert first.status_code == 200, first.text
    assert second.status_code == 409

def test_health(client: TestClient):
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"


def test_fee_calc_without_internal_token_is_rejected(client: TestClient):
            if not settings.internal_token:
                pytest.skip("INTERNAL_TOKEN ayarlı değil")
            now = datetime.now(timezone.utc)
            response = client.post(
                    "/api/v1/billing/parking-fee/calc",
                    json={
                        "session_id": "outsider-session",
                        "started_at": now.isoformat(),
                        "ended_at": (now + timedelta(minutes=10)).isoformat(),
                        },
                        )
            assert response.status_code in (401, 403)
