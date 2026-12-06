
import pytest

from fastapi.testclient import TestClient

from app.database import get_db
from app.main import app


@pytest.fixture
def client(db, monkeypatch):
    monkeypatch.setenv(
        "JWT_SECRET_KEY",
        "test-only-secret-key-at-least-32-characters"
    )

    app.dependency_overrides[get_db] = lambda: db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.pop(get_db, None)


def register_user(client, email="auth-test@example.com"):
    return client.post(
        "/api/auth/register",
        json={
            "name": "Test User",
            "email": email,
            "password": "TestPassword123!"
        }
    )


def test_registration(client):
    response = register_user(client)

    assert response.status_code == 201
    assert "access_token" in response.json()
    assert "password_hash" not in response.json()["user"]


def test_duplicate_registration(client):
    register_user(client)

    response = register_user(
        client,
        "AUTH-TEST@example.com"
    )

    assert response.status_code == 409


def test_login(client):
    register_user(client)

    response = client.post(
        "/api/auth/login",
        json={
            "email": "auth-test@example.com",
            "password": "TestPassword123!"
        }
    )

    assert response.status_code == 200
    assert "access_token" in response.json()


def test_incorrect_password(client):
    register_user(client)

    response = client.post(
        "/api/auth/login",
        json={
            "email": "auth-test@example.com",
            "password": "incorrect"
        }
    )

    assert response.status_code == 401


def test_authenticated_user(client):
    token = register_user(client).json()["access_token"]

    response = client.get(
        "/api/auth/me",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 200
    assert response.json()["email"] == "auth-test@example.com"


def test_missing_token(client):
    response = client.get("/api/auth/me")

    assert response.status_code == 401


def test_invalid_token(client):
    response = client.get(
        "/api/auth/me",
        headers={
            "Authorization": "Bearer invalid-token"
        }
    )

    assert response.status_code == 401


def test_cross_user_access(client):
    first_user = register_user(client).json()

    second_user = register_user(
        client,
        "other@example.com"
    ).json()

    other_id = second_user["user"]["user_id"]
    token = first_user["access_token"]

    response = client.post(
        f"/users/{other_id}/checkins",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 404
