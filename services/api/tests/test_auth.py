"""OP-5 testleri: kayıt, giriş, kilit, belirteç."""

import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.modules.auth.security import decode_access_token

PASSWORD = "GucluParola123"


def register(client: TestClient, email: str = "ayse@example.com") -> None:
    response = client.post(
        "/v1/auth/register", json={"email": email, "password": PASSWORD}
    )
    assert response.status_code == 201, response.text


def login(client: TestClient, email: str = "ayse@example.com", password: str = PASSWORD):
    return client.post("/v1/auth/login", json={"email": email, "password": password})


def test_register_returns_user_and_normalizes_email(client: TestClient) -> None:
    response = client.post(
        "/v1/auth/register", json={"email": "  Ayse@Example.COM ", "password": PASSWORD}
    )
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "ayse@example.com"
    assert body["role"] == "user"
    assert "password" not in body and "password_hash" not in body


def test_register_rejects_duplicate_email(client: TestClient) -> None:
    register(client)
    response = client.post(
        "/v1/auth/register", json={"email": "ayse@example.com", "password": PASSWORD}
    )
    assert response.status_code == 409


@pytest.mark.parametrize("password", ["kisa1", "sadeceharf", "1234567890"])
def test_register_rejects_weak_password(client: TestClient, password: str) -> None:
    response = client.post(
        "/v1/auth/register", json={"email": "zayif@example.com", "password": password}
    )
    assert response.status_code == 422


def test_password_is_stored_as_argon2id_hash(client: TestClient, db_path: Path) -> None:
    register(client)
    with sqlite3.connect(db_path) as connection:
        stored = connection.execute("SELECT password_hash FROM users").fetchone()[0]
    assert PASSWORD not in stored
    assert stored.startswith("$argon2id$")


def test_login_returns_short_lived_access_and_refresh_token(client: TestClient) -> None:
    register(client)
    response = login(client)
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == 15 * 60
    assert len(body["refresh_token"]) > 40

    payload = decode_access_token(body["access_token"])
    assert payload["type"] == "access"
    assert payload["role"] == "user"
    assert int(payload["exp"]) - int(payload["iat"]) == 15 * 60  # type: ignore[arg-type]


def test_login_rejects_wrong_password(client: TestClient) -> None:
    register(client)
    response = login(client, password="YanlisParola123")
    assert response.status_code == 401
    assert response.json()["detail"] == "E-posta veya parola hatalı."


def test_login_does_not_reveal_unknown_email(client: TestClient) -> None:
    response = login(client, email="yok@example.com")
    assert response.status_code == 401
    assert response.json()["detail"] == "E-posta veya parola hatalı."


def test_five_failed_logins_lock_the_account(client: TestClient) -> None:
    register(client)
    for _ in range(4):
        assert login(client, password="YanlisParola123").status_code == 401

    fifth = login(client, password="YanlisParola123")
    assert fifth.status_code == 423
    assert "Retry-After" in fifth.headers

    # Kilit sırasında doğru parola da geçmez.
    blocked = login(client)
    assert blocked.status_code == 423


def test_audit_log_records_register_and_login(client: TestClient, db_path: Path) -> None:
    register(client)
    login(client)
    with sqlite3.connect(db_path) as connection:
        actions = {
            row[0] for row in connection.execute("SELECT action FROM audit_logs").fetchall()
        }
    assert "auth.register" in actions
    assert "auth.login_success" in actions


def test_refresh_reuse_revokes_remaining_sessions(client: TestClient) -> None:
    register(client)
    first = login(client).json()

    rotated = client.post("/v1/auth/refresh", json={"refresh_token": first["refresh_token"]})
    assert rotated.status_code == 200
    second = rotated.json()
    assert second["refresh_token"] != first["refresh_token"]
    old_access = client.get(
        "/v1/me", headers={"Authorization": f"Bearer {first['access_token']}"}
    )
    assert old_access.status_code == 401
    current_access = client.get(
        "/v1/me", headers={"Authorization": f"Bearer {second['access_token']}"}
    )
    assert current_access.status_code == 200

    reuse = client.post("/v1/auth/refresh", json={"refresh_token": first["refresh_token"]})
    assert reuse.status_code == 401

    third = client.post("/v1/auth/refresh", json={"refresh_token": second["refresh_token"]})
    assert third.status_code == 401
    revoked_access = client.get(
        "/v1/me", headers={"Authorization": f"Bearer {second['access_token']}"}
    )
    assert revoked_access.status_code == 401


def test_logout_revokes_refresh_token(client: TestClient) -> None:
    register(client)
    tokens = login(client).json()

    logout = client.post("/v1/auth/logout", json={"refresh_token": tokens["refresh_token"]})
    assert logout.status_code == 200
    access_after_logout = client.get(
        "/v1/me", headers={"Authorization": f"Bearer {tokens['access_token']}"}
    )
    assert access_after_logout.status_code == 401

    after = client.post("/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert after.status_code == 401


def test_refresh_rejects_unknown_token(client: TestClient) -> None:
    response = client.post("/v1/auth/refresh", json={"refresh_token": "x" * 64})
    assert response.status_code == 401
