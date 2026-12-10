"""Aşama 4 testleri: engel bildirimi ve alternatif rota."""

from datetime import UTC, datetime, timedelta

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


def _org_token(client: TestClient, db_path, email: str, role: str = "org_admin") -> str:
    import sqlite3

    _register(client, email)
    with sqlite3.connect(db_path) as connection:
        connection.execute("UPDATE users SET role=? WHERE email=?", (role, email))
        connection.commit()
    response = client.post("/v1/auth/login", json={"email": email, "password": PASSWORD})
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def test_create_barrier(client: TestClient) -> None:
    token = _user_token(client, "barrieruser@example.com")
    response = client.post(
        "/v1/barriers",
        json={"barrier_type": "stairs", "latitude": 41.0, "longitude": 29.0, "severity": "high"},
        headers=_headers(token),
    )
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["barrier_type"] == "stairs"
    assert data["status"] == "active"
    assert "reporter_id" not in data
    assert "resolved_by" not in data


def test_create_barrier_invalid_type(client: TestClient) -> None:
    token = _user_token(client, "barrieruser2@example.com")
    response = client.post(
        "/v1/barriers",
        json={"barrier_type": "nope", "latitude": 41.0, "longitude": 29.0},
        headers=_headers(token),
    )
    assert response.status_code == 400


def test_list_barriers_bbox(client: TestClient) -> None:
    token = _user_token(client, "barrieruser3@example.com")
    client.post(
        "/v1/barriers",
        json={"barrier_type": "stairs", "latitude": 41.0, "longitude": 29.0},
        headers=_headers(token),
    )
    response = client.get(
        "/v1/barriers",
        params={"min_lat": 40.0, "max_lat": 42.0, "min_lon": 28.0, "max_lon": 30.0},
    )
    assert response.status_code == 200
    assert len(response.json()) >= 1
    for item in response.json():
        assert "reporter_id" not in item
        assert "resolved_by" not in item


def test_expired_barrier_not_listed(client: TestClient) -> None:
    token = _user_token(client, "barrieruser4@example.com")
    past = (datetime.now(UTC) - timedelta(hours=1)).isoformat()
    client.post(
        "/v1/barriers",
        json={
            "barrier_type": "stairs",
            "latitude": 41.0,
            "longitude": 29.0,
            "expected_resolution_at": past,
        },
        headers=_headers(token),
    )
    response = client.get(
        "/v1/barriers",
        params={"min_lat": 40.0, "max_lat": 42.0, "min_lon": 28.0, "max_lon": 30.0},
    )
    assert response.status_code == 200
    assert response.json() == []


def test_resolve_barrier_permission(client: TestClient, db_path) -> None:
    user_token = _user_token(client, "barrieruser5@example.com")
    created = client.post(
        "/v1/barriers",
        json={"barrier_type": "stairs", "latitude": 41.0, "longitude": 29.0},
        headers=_headers(user_token),
    )
    bid = created.json()["id"]
    response = client.patch(
        f"/v1/barriers/{bid}/resolve",
        json={"status": "resolved"},
        headers=_headers(user_token),
    )
    assert response.status_code == 403

    org_token = _org_token(client, db_path, "orgresolve@example.com")
    response = client.patch(
        f"/v1/barriers/{bid}/resolve",
        json={"status": "resolved", "note": "tamam"},
        headers=_headers(org_token),
    )
    assert response.status_code == 403

    city_token = _org_token(client, db_path, "cityresolve@example.com", role="city_admin")
    response = client.patch(
        f"/v1/barriers/{bid}/resolve",
        json={"status": "resolved", "note": "tamam"},
        headers=_headers(city_token),
    )
    assert response.status_code == 200
    assert response.json()["status"] == "resolved"
    assert "resolved_by" not in response.json()


def test_route_options_at_least_two(client: TestClient) -> None:
    token = _user_token(client, "optuser@example.com")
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
    response = client.post(f"/v1/routes/{rid}/options", headers=_headers(token))
    assert response.status_code == 200
    assert len(response.json()) >= 2


def test_replan_creates_route(client: TestClient) -> None:
    token = _user_token(client, "replanuser@example.com")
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
    response = client.post(f"/v1/routes/{rid}/replan", headers=_headers(token))
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "ready"


def test_barriers_public_no_personal_data(client: TestClient) -> None:
    response = client.get("/v1/barriers")
    assert response.status_code == 200
    for item in response.json():
        assert "email" not in item
        assert "reporter_id" not in item
        assert "resolved_by" not in item


def test_entrance_barrier_is_linked_to_place_and_excluded_on_replan(
    client: TestClient, db_path
) -> None:
    org_token = _org_token(client, db_path, "entranceorg@example.com")
    place_response = client.post(
        "/v1/places",
        json={
            "name": "Engelli erişim testi",
            "latitude": 41.0,
            "longitude": 29.0,
        },
        headers=_headers(org_token),
    )
    assert place_response.status_code == 201, place_response.text
    place_id = place_response.json()["id"]

    entrance_response = client.post(
        f"/v1/places/{place_id}/entrances",
        json={"name": "Yan giriş", "latitude": 41.0, "longitude": 29.0},
        headers=_headers(org_token),
    )
    assert entrance_response.status_code == 201, entrance_response.text
    entrance_id = entrance_response.json()["id"]

    user_token = _user_token(client, "entrancebarrier@example.com")
    route_response = client.post(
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
    assert route_response.status_code == 201, route_response.text

    barrier_response = client.post(
        "/v1/barriers",
        json={"barrier_type": "closed_entrance", "entrance_id": entrance_id},
        headers=_headers(user_token),
    )
    assert barrier_response.status_code == 201, barrier_response.text
    assert barrier_response.json()["place_id"] == place_id

    replanned = client.post(
        f"/v1/routes/{route_response.json()['id']}/replan",
        headers=_headers(user_token),
    )
    assert replanned.status_code == 201, replanned.text
    assert all(step.get("place_id") != place_id for step in replanned.json()["steps"])
