"""Aşama 1: erişilebilirlik profili ve tercihler."""

from fastapi.testclient import TestClient

from tests.helpers import auth_header, new_user


def test_profile_requires_login(client: TestClient) -> None:
    response = client.get("/v1/me/profile")
    assert response.status_code == 401


def test_profile_defaults_to_empty_needs(client: TestClient) -> None:
    headers = auth_header(new_user(client))
    response = client.get("/v1/me/profile", headers=headers)
    assert response.status_code == 200
    assert response.json()["needs"] == []


def test_profile_saves_and_returns_needs(client: TestClient) -> None:
    headers = auth_header(new_user(client))
    payload = {
        "name": "Günlük",
        "needs": ["no_stairs", "elevator", "few_transfers"],
        "notes": "Asansör şart.",
    }
    saved = client.put("/v1/me/profile", json=payload, headers=headers)
    assert saved.status_code == 200
    assert saved.json()["needs"] == ["no_stairs", "elevator", "few_transfers"]

    again = client.get("/v1/me/profile", headers=headers)
    assert again.json()["name"] == "Günlük"


def test_profile_rejects_unknown_need(client: TestClient) -> None:
    headers = auth_header(new_user(client))
    response = client.put(
        "/v1/me/profile", json={"name": "X", "needs": ["ucan_halı"]}, headers=headers
    )
    assert response.status_code == 422


def test_profile_removes_duplicate_needs(client: TestClient) -> None:
    headers = auth_header(new_user(client))
    response = client.put(
        "/v1/me/profile",
        json={"name": "X", "needs": ["ramp", "ramp", "elevator"]},
        headers=headers,
    )
    assert response.json()["needs"] == ["ramp", "elevator"]


def test_preferences_roundtrip(client: TestClient) -> None:
    headers = auth_header(new_user(client))
    default = client.get("/v1/me/preferences", headers=headers)
    assert default.json()["locale"] == "tr"

    saved = client.put(
        "/v1/me/preferences",
        json={"locale": "ar", "settings": {"contrast": "high", "font_scale": 1.5}},
        headers=headers,
    )
    assert saved.status_code == 200
    assert saved.json()["locale"] == "ar"


def test_preferences_reject_unknown_locale(client: TestClient) -> None:
    headers = auth_header(new_user(client))
    response = client.put("/v1/me/preferences", json={"locale": "de"}, headers=headers)
    assert response.status_code == 422


def test_access_need_catalog_is_public(client: TestClient) -> None:
    response = client.get("/v1/access-needs")
    assert response.status_code == 200
    codes = {item["code"] for item in response.json()}
    assert {"no_stairs", "ramp", "elevator", "stroller", "screen_reader"} <= codes
    assert len(codes) == 15
