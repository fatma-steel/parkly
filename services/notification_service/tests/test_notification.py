"""Notification ownership and internal-authentication tests."""

import pytest
from fastapi.testclient import TestClient

from py_common.auth import create_access_token
from py_common.config import settings
from services.notification_service.app import main as main_module
from services.notification_service.app.api import routes
from services.notification_service.app.db.repositories.notifications import InMemoryNotificationRepository
from services.notification_service.app.main import app
from services.notification_service.app.services.notification import NotificationService


@pytest.fixture()
def client():
    repository = InMemoryNotificationRepository()
    routes.service = NotificationService(repository)
    main_module.repository = repository
    with TestClient(app) as test_client:
        yield test_client


def token(user_id: str) -> dict[str, str]:
    access = create_access_token(user_id, ["DRIVER"])
    return {"Authorization": f"Bearer {access}"}


def internal_headers() -> dict[str, str]:
    return {"X-Internal-Token": settings.internal_token}


def test_notify_requires_internal_token(client: TestClient):
    payload = {
        "user_id": "user-1",
        "type": "PARKING_SESSION",
        "title": "Oturum başladı",
        "body": "Otopark oturumunuz başladı.",
        "channel": "IN_APP",
    }
    denied = client.post("/api/v1/notifications/notify", json=payload)
    accepted = client.post(
        "/api/v1/notifications/notify",
        json=payload,
        headers=internal_headers(),
    )
    assert denied.status_code == 401
    assert accepted.status_code == 200, accepted.text


def test_user_sees_only_own_notifications_and_can_mark_read(client: TestClient):
    for user_id in ("user-1", "user-2"):
        response = client.post(
            "/api/v1/notifications/notify",
            json={
                "user_id": user_id,
                "type": "SYSTEM",
                "title": "Test",
                "body": f"Hello {user_id}",
                "channel": "IN_APP",
            },
            headers=internal_headers(),
        )
        assert response.status_code == 200

    own = client.get("/api/v1/notifications/me", headers=token("user-1"))
    assert own.status_code == 200
    assert len(own.json()) == 1
    assert own.json()[0]["user_id"] == "user-1"

    other_id = client.get("/api/v1/notifications/me", headers=token("user-2")).json()[0]["id"]
    forbidden_lookup = client.patch(
        f"/api/v1/notifications/{other_id}/read",
        headers=token("user-1"),
    )
    assert forbidden_lookup.status_code == 404

    notification_id = own.json()[0]["id"]
    marked = client.patch(
        f"/api/v1/notifications/{notification_id}/read",
        headers=token("user-1"),
    )
    assert marked.status_code == 200
    assert marked.json()["read"] is True


def test_preferences_and_support_ticket_are_user_scoped(client: TestClient):
    updated = client.put(
        "/api/v1/notifications/me/preferences",
        json={"email_enabled": False, "sms_enabled": True, "push_enabled": False, "in_app_enabled": True},
        headers=token("user-1"),
    )
    assert updated.status_code == 200
    assert updated.json()["email_enabled"] is False

    ticket = client.post(
        "/api/v1/notifications/support/tickets",
        json={"subject": "Şarj sorunu", "description": "Charger bağlantısı kesildi", "priority": "HIGH"},
        headers=token("user-1"),
    )
    assert ticket.status_code == 200
    tickets = client.get("/api/v1/notifications/support/tickets/me", headers=token("user-1"))
    assert tickets.status_code == 200
    assert len(tickets.json()) == 1

def  test_health(client: TestClient):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"