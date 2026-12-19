import pytest
from fastapi.testclient import TestClient
from py_common.auth import create_access_token

from services.auth_service.app.api import routes
from services.auth_service.app.db.repositories.users import InMemoryAuthRepository
from services.auth_service.app.main import app
from services.auth_service.app.services.auth import AuthService


@pytest.fixture()
def client():
    routes.service = AuthService(InMemoryAuthRepository())
    with TestClient(app) as test_client:
        yield test_client


def test_register_login_me_refresh_and_revoke(client: TestClient):
    registered = client.post(
        "/auth/register",
        json={
            "email": "driver@example.com",
            "phone": "+905551112233",
            "password": "Driver123!",
            "full_name": "Test Driver",
        },
    )
    assert registered.status_code == 200
    assert registered.json()["roles"] == ["DRIVER"]

    login = client.post(
        "/auth/login",
        json={"email": "driver@example.com", "password": "Driver123!"},
    )
    assert login.status_code == 200
    tokens = login.json()
    assert tokens["access_token"]
    assert tokens["refresh_token"]

    me = client.get("/auth/me", headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert me.status_code == 200
    assert me.json()["email"] == "driver@example.com"

    refreshed = client.post("/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert refreshed.status_code == 200
    assert refreshed.json()["refresh_token"] != tokens["refresh_token"]

    revoked = client.post("/auth/logout", json={"refresh_token": refreshed.json()["refresh_token"]})
    assert revoked.status_code == 200
    assert revoked.json()["revoked"] is True

    rejected = client.post("/auth/refresh", json={"refresh_token": refreshed.json()["refresh_token"]})
    assert rejected.status_code == 401

def test_health(client: TestClient):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_login_with_wrong_password_is_rejected(client: TestClient):
        client.post(
            "/auth/register",
            json={
                "email": "wrong@example.com",
                "phone": "+905550000000",
                "password": "Correct123!",
                "full_name": "Wrong Password",
                },
                )
        response = client.post(
            "/auth/login",
            json={"email": "wrong@example.com","password": "Yanlis123!"},
            )
        assert response.status_code == 401

def test_driver_cannot_list_users(client: TestClient):
     client.post(
          "/auth/register",
          json={
               "email": "normal@example.com",
               "phone": "+905551234567",
               "password": "Normal123!",
               "full_name": "Normal Driver",
               },
               )
     login = client.post(
          "/auth/login",
          json={"email": "normal@example.com", "password": "Normal123!"},
          )
     token = login.json()["access_token"]

     response = client.get("/auth/users", headers={"Authorization": f"Bearer {token}"})
     assert response.status_code == 403

def test_admin_can_assign_role(client: TestClient):
    registered = client.post(
        "/auth/register",
        json={
            "email": "promote@example.com",
            "phone": "+905557654321",
            "password": "Promote123!",
            "full_name": "Future Operator",
            },
            )
    user_id = registered.json()["id"]

    admin_token = create_access_token("test-admin", ["ADMIN"])

    response = client.post(
        f"/auth/users/{user_id}/roles",
        json={"role_code": "OPERATOR"},
    headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
    assert "OPERATOR" in response.json()["roles"]
