"""Aşama 1: yönetici yetkisi ve rol değiştirme."""

import sqlite3
import uuid
from pathlib import Path

from fastapi.testclient import TestClient

from tests.helpers import auth_header, new_user


def make_admin(db_path: Path, email: str) -> None:
    with sqlite3.connect(db_path) as connection:
        connection.execute("UPDATE users SET role = 'platform_admin' WHERE email = ?", (email,))
        connection.commit()


def test_list_users_requires_admin(client: TestClient) -> None:
    tokens = new_user(client)
    response = client.get("/v1/admin/users", headers=auth_header(tokens))
    assert response.status_code == 403


def test_unauthenticated_admin_call_is_401(client: TestClient) -> None:
    assert client.get("/v1/admin/users").status_code == 401


def test_admin_lists_users(client: TestClient, db_path: Path) -> None:
    new_user(client, "admin@example.com")
    make_admin(db_path, "admin@example.com")
    tokens = client.post(
        "/v1/auth/login", json={"email": "admin@example.com", "password": "GucluParola123"}
    ).json()

    response = client.get("/v1/admin/users", headers=auth_header(tokens))
    assert response.status_code == 200
    assert response.json()[0]["email"] == "admin@example.com"


def test_admin_changes_role(client: TestClient, db_path: Path) -> None:
    new_user(client, "admin@example.com")
    new_user(client, "hedef@example.com")
    make_admin(db_path, "admin@example.com")

    admin_tokens = client.post(
        "/v1/auth/login", json={"email": "admin@example.com", "password": "GucluParola123"}
    ).json()

    with sqlite3.connect(db_path) as connection:
        target_id = connection.execute(
            "SELECT id FROM users WHERE email = 'hedef@example.com'"
        ).fetchone()[0]

    response = client.patch(
        f"/v1/admin/users/{target_id}/role",
        json={"role": "city_admin"},
        headers=auth_header(admin_tokens),
    )
    assert response.status_code == 200
    assert response.json()["role"] == "city_admin"

    with sqlite3.connect(db_path) as connection:
        role = connection.execute(
            "SELECT role FROM users WHERE email = 'hedef@example.com'"
        ).fetchone()[0]
    assert role == "city_admin"


def test_admin_rejects_unknown_role(client: TestClient, db_path: Path) -> None:
    new_user(client, "admin@example.com")
    make_admin(db_path, "admin@example.com")
    tokens = client.post(
        "/v1/auth/login", json={"email": "admin@example.com", "password": "GucluParola123"}
    ).json()

    response = client.patch(
        f"/v1/admin/users/{uuid.uuid4()}/role",
        json={"role": "root"},
        headers=auth_header(tokens),
    )
    assert response.status_code == 422
