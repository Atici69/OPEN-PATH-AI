"""Aşama 1: hesap, oturum, e-posta doğrulama, parola sıfırlama."""

import sqlite3
from pathlib import Path

from fastapi.testclient import TestClient

from tests.helpers import PASSWORD, auth_header, login, new_user, register


def test_me_returns_current_user(client: TestClient) -> None:
    tokens = new_user(client)
    response = client.get("/v1/me", headers=auth_header(tokens))
    assert response.status_code == 200
    body = response.json()
    assert body["email"] == "ayse@example.com"
    assert body["email_verified"] is False


def test_session_list_shows_device(client: TestClient) -> None:
    tokens = new_user(client)
    login(client, device="Ayse laptop")
    sessions = client.get("/v1/me/sessions", headers=auth_header(tokens)).json()
    names = [item["device_name"] for item in sessions]
    assert "Ayse laptop" in names


def test_session_can_be_revoked(client: TestClient) -> None:
    tokens = new_user(client)
    other = login(client, device="Old phone")
    sessions = client.get("/v1/me/sessions", headers=auth_header(tokens)).json()
    target = next(item for item in sessions if item["device_name"] == "Old phone")

    revoked = client.delete(f"/v1/me/sessions/{target['id']}", headers=auth_header(tokens))
    assert revoked.status_code == 200
    after = client.post("/v1/auth/refresh", json={"refresh_token": other["refresh_token"]})
    assert after.status_code == 401
    old_access = client.get("/v1/me", headers=auth_header(other))
    assert old_access.status_code == 401


def test_email_verification_flow(client: TestClient) -> None:
    tokens = new_user(client)
    requested = client.post("/v1/auth/email/request", headers=auth_header(tokens))
    assert requested.status_code == 200
    body = requested.json()
    assert body["delivery"] == "demo"
    assert body["debug_token"]

    confirmed = client.post("/v1/auth/email/confirm", json={"token": body["debug_token"]})
    assert confirmed.status_code == 200

    me = client.get("/v1/me", headers=auth_header(tokens)).json()
    assert me["email_verified"] is True

    reuse = client.post("/v1/auth/email/confirm", json={"token": body["debug_token"]})
    assert reuse.status_code == 400


def test_password_reset_changes_password_and_revokes_sessions(client: TestClient) -> None:
    tokens = new_user(client)
    requested = client.post("/v1/auth/password/forgot", json={"email": "ayse@example.com"})
    assert requested.status_code == 200
    token = requested.json()["debug_token"]
    assert token

    new_password = "YeniParola456"
    reset = client.post(
        "/v1/auth/password/reset", json={"token": token, "new_password": new_password}
    )
    assert reset.status_code == 200

    assert client.post(
        "/v1/auth/login", json={"email": "ayse@example.com", "password": PASSWORD}
    ).status_code == 401
    assert client.post(
        "/v1/auth/login", json={"email": "ayse@example.com", "password": new_password}
    ).status_code == 200
    assert client.post(
        "/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
    ).status_code == 401
    assert client.get("/v1/me", headers=auth_header(tokens)).status_code == 401


def test_password_forgot_does_not_reveal_unknown_email(client: TestClient) -> None:
    response = client.post("/v1/auth/password/forgot", json={"email": "yok@example.com"})
    assert response.status_code == 200
    assert response.json()["debug_token"] is None


def test_export_contains_profile_and_account(client: TestClient) -> None:
    tokens = new_user(client)
    headers = auth_header(tokens)
    client.put("/v1/me/profile", json={"name": "Ev", "needs": ["ramp"]}, headers=headers)

    export = client.get("/v1/me/export", headers=headers)
    assert export.status_code == 200
    body = export.json()
    assert body["user"]["email"] == "ayse@example.com"
    assert body["access_profile"]["needs"] == ["ramp"]
    assert isinstance(body["security_events"], list)


def test_delete_account_blocks_login_and_refresh(client: TestClient, db_path: Path) -> None:
    tokens = new_user(client)
    deleted = client.delete("/v1/me", headers=auth_header(tokens))
    assert deleted.status_code == 204

    assert client.post(
        "/v1/auth/login", json={"email": "ayse@example.com", "password": PASSWORD}
    ).status_code == 401
    assert client.post(
        "/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
    ).status_code == 401
    assert client.get("/v1/me", headers=auth_header(tokens)).status_code == 401

    with sqlite3.connect(db_path) as connection:
        email, active = connection.execute(
            "SELECT email, is_active FROM users WHERE deleted_at IS NOT NULL"
        ).fetchone()
    assert email.startswith("deleted+")
    assert active == 0


def test_register_again_after_delete_is_possible(client: TestClient) -> None:
    tokens = new_user(client)
    client.delete("/v1/me", headers=auth_header(tokens))
    register(client, "ayse@example.com")
    assert login(client)["token_type"] == "bearer"
