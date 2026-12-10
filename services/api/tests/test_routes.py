"""Aşama 3 testleri: harita ve rota."""

import sqlite3

from fastapi.testclient import TestClient

PASSWORD = "GucluParola123"


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _register(client: TestClient, email: str) -> None:
    response = client.post("/v1/auth/register", json={"email": email, "password": PASSWORD})
    assert response.status_code == 201, response.text


def _user_token(client: TestClient, email: str) -> str:
    _register(client, email)
    response = client.post("/v1/auth/login", json={"email": email, "password": PASSWORD})
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def _org_token(client: TestClient, db_path, email: str) -> str:
    _register(client, email)
    with sqlite3.connect(db_path) as connection:
        connection.execute("UPDATE users SET role='org_admin' WHERE email=?", (email,))
        connection.commit()
    response = client.post("/v1/auth/login", json={"email": email, "password": PASSWORD})
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def test_map_places_bbox(client: TestClient, db_path) -> None:
    token = _org_token(client, db_path, "orgmap@example.com")
    client.post(
        "/v1/places",
        json={"name": "Mekan", "latitude": 41.0, "longitude": 29.0},
        headers=_headers(token),
    )
    response = client.get(
        "/v1/map/places",
        params={"min_lat": 40.0, "max_lat": 42.0, "min_lon": 28.0, "max_lon": 30.0},
    )
    assert response.status_code == 200
    assert len(response.json()) >= 1


def test_map_places_invalid_bbox(client: TestClient) -> None:
    response = client.get(
        "/v1/map/places",
        params={"min_lat": 42.0, "max_lat": 40.0, "min_lon": 28.0, "max_lon": 30.0},
    )
    assert response.status_code == 400


def test_create_route(client: TestClient, db_path) -> None:
    user_token = _user_token(client, "routeuser@example.com")
    response = client.post(
        "/v1/routes",
        json={
            "origin_latitude": 41.0,
            "origin_longitude": 29.0,
            "destination_latitude": 41.01,
            "destination_longitude": 29.01,
            "needs": [],
        },
        headers=_headers(user_token),
    )
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "ready"
    assert len(data["steps"]) >= 1


def test_route_history_user_specific(client: TestClient) -> None:
    t1 = _user_token(client, "u1@example.com")
    t2 = _user_token(client, "u2@example.com")
    client.post(
        "/v1/routes",
        json={
            "origin_latitude": 41.0,
            "origin_longitude": 29.0,
            "destination_latitude": 41.01,
            "destination_longitude": 29.01,
            "needs": [],
        },
        headers=_headers(t1),
    )
    r2 = client.get("/v1/routes", headers=_headers(t2))
    assert r2.status_code == 200
    assert r2.json() == []


def test_route_feedback(client: TestClient) -> None:
    token = _user_token(client, "fb@example.com")
    created = client.post(
        "/v1/routes",
        json={
            "origin_latitude": 41.0,
            "origin_longitude": 29.0,
            "destination_latitude": 41.01,
            "destination_longitude": 29.01,
            "needs": [],
        },
        headers=_headers(token),
    )
    rid = created.json()["id"]
    response = client.post(
        f"/v1/routes/{rid}/feedback",
        json={"rating": 5, "comment": "iyi"},
        headers=_headers(token),
    )
    assert response.status_code == 204


def test_map_places_no_personal_data(client: TestClient) -> None:
    response = client.get(
        "/v1/map/places",
        params={"min_lat": 0, "max_lat": 1, "min_lon": 0, "max_lon": 1},
    )
    assert response.status_code == 200
    for item in response.json():
        assert "email" not in item
        assert "user_id" not in item
