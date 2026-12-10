"""Aşama 3 testleri: harita ve rota."""

import sqlite3

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.modules.routes import service as route_service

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


def test_route_rejects_needs_not_supported_by_demo_engine(client: TestClient) -> None:
    token = _user_token(client, "unsupported-route-need@example.com")
    response = client.post(
        "/v1/routes",
        json={
            "origin_latitude": 41.0,
            "origin_longitude": 29.0,
            "destination_latitude": 41.01,
            "destination_longitude": 29.01,
            "needs": ["gentle_slope"],
        },
        headers=_headers(token),
    )
    assert response.status_code == 422
    assert "henüz uygulamıyor" in response.text


def test_step_free_route_requires_accessible_public_entrance(client: TestClient, db_path) -> None:
    org_token = _org_token(client, db_path, "stepfree-org@example.com")
    place = client.post(
        "/v1/places",
        json={"name": "Step-free candidate", "latitude": 41.005, "longitude": 29.005},
        headers=_headers(org_token),
    ).json()
    entrance = client.post(
        f"/v1/places/{place['id']}/entrances",
        json={"name": "Restricted entrance", "is_public": False},
        headers=_headers(org_token),
    ).json()
    client.post(
        f"/v1/places/{place['id']}/features",
        json={
            "feature_type": "ramp",
            "status": "accessible",
            "entrance_id": entrance["id"],
        },
        headers=_headers(org_token),
    )
    user_token = _user_token(client, "stepfree-user@example.com")
    payload = {
        "origin_latitude": 41.0,
        "origin_longitude": 29.0,
        "destination_latitude": 41.01,
        "destination_longitude": 29.01,
        "needs": ["no_stairs"],
    }
    denied = client.post("/v1/routes", json=payload, headers=_headers(user_token))
    assert denied.status_code == 201
    assert all(step.get("place_id") != place["id"] for step in denied.json()["steps"])

    opened = client.patch(
        f"/v1/places/entrances/{entrance['id']}",
        json={"is_public": True},
        headers=_headers(org_token),
    )
    assert opened.status_code == 200
    allowed = client.post("/v1/routes", json=payload, headers=_headers(user_token))
    assert allowed.status_code == 201
    assert any(step.get("place_id") == place["id"] for step in allowed.json()["steps"])


def test_route_options_do_not_duplicate_existing_step_free_constraint(client: TestClient) -> None:
    token = _user_token(client, "stepfree-options@example.com")
    created = client.post(
        "/v1/routes",
        json={
            "origin_latitude": 41.0,
            "origin_longitude": 29.0,
            "destination_latitude": 41.01,
            "destination_longitude": 29.01,
            "needs": ["no_stairs"],
        },
        headers=_headers(token),
    )
    assert created.status_code == 201, created.text
    response = client.post(
        f"/v1/routes/{created.json()['id']}/options",
        headers=_headers(token),
    )
    assert response.status_code == 200
    assert len(response.json()) == 1


def test_valhalla_provider_persists_geometry_and_marks_accessibility_unknown(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    token = _user_token(client, "valhalla-route@example.com")
    monkeypatch.setattr(settings, "valhalla_base_url", "http://valhalla.test")

    async def fake_fetch(
        origin_lat: float, origin_lon: float, dest_lat: float, dest_lon: float
    ) -> dict[str, object]:
        return {
            "trip": {
                "legs": [
                    {
                        "shape": "AAAA",
                        "summary": {"length": 1.2, "time": 600},
                        "maneuvers": [
                            {
                                "instruction": "Continue along the pedestrian path",
                                "length": 1.2,
                                "time": 600,
                            }
                        ],
                    }
                ]
            }
        }

    monkeypatch.setattr(route_service, "_fetch_valhalla_route", fake_fetch)
    response = client.post(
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
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["profile_snapshot"]["provider"] == "valhalla"
    assert body["profile_snapshot"]["accessibility_status"] == "not_verified"
    assert len(body["geometry"]) == 2
    assert body["steps"][0]["instruction"] == "Continue along the pedestrian path"
    assert body["steps"][0]["distance_m"] == 1200.0


def test_valhalla_provider_does_not_claim_step_free_access(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    token = _user_token(client, "valhalla-stepfree@example.com")
    monkeypatch.setattr(settings, "valhalla_base_url", "http://valhalla.test")
    response = client.post(
        "/v1/routes",
        json={
            "origin_latitude": 41.0,
            "origin_longitude": 29.0,
            "destination_latitude": 41.01,
            "destination_longitude": 29.01,
            "needs": ["no_stairs"],
        },
        headers=_headers(token),
    )
    assert response.status_code == 422
    assert "basamaksız erişimi doğrulamaz" in response.text


def test_valhalla_route_replan_requires_barrier_aware_provider(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    token = _user_token(client, "valhalla-replan@example.com")
    monkeypatch.setattr(settings, "valhalla_base_url", "http://valhalla.test")

    async def fake_fetch(
        origin_lat: float, origin_lon: float, dest_lat: float, dest_lon: float
    ) -> dict[str, object]:
        return {
            "trip": {
                "legs": [
                    {
                        "shape": "AAAA",
                        "summary": {"length": 1.2, "time": 600},
                        "maneuvers": [{"instruction": "Continue", "length": 1.2, "time": 600}],
                    }
                ]
            }
        }

    monkeypatch.setattr(route_service, "_fetch_valhalla_route", fake_fetch)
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
    assert created.status_code == 201, created.text
    replanned = client.post(
        f"/v1/routes/{created.json()['id']}/replan", headers=_headers(token)
    )
    assert replanned.status_code == 422
    assert "yeniden planlama henüz yapılandırılmadı" in replanned.text
