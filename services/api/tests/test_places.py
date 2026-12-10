"""Aşama 2 testleri: mekân, giriş, erişim özelliği, kanıt ve durum motoru."""

import sqlite3
import uuid
from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient

PASSWORD = "GucluParola123"


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _register(client: TestClient, email: str) -> None:
    response = client.post("/v1/auth/register", json={"email": email, "password": PASSWORD})
    assert response.status_code == 201, response.text


def _set_role(db_path, email: str, role: str, org_id=None) -> None:
    with sqlite3.connect(db_path) as connection:
        if org_id is None:
            connection.execute("UPDATE users SET role=? WHERE email=?", (role, email))
        else:
            connection.execute(
                "UPDATE users SET role=?, organization_id=? WHERE email=?",
                (role, str(org_id), email),
            )
        connection.commit()


def _org_token(
    client: TestClient, db_path, email: str, role: str = "org_admin", org_id=None
) -> str:
    _register(client, email)
    if role in {"org_staff", "org_admin"} and org_id is None:
        slug = email.replace("@", "-").replace(".", "-")
        org_id = _create_org(db_path, f"Organization {email}", slug)
    _set_role(db_path, email, role, org_id)
    response = client.post("/v1/auth/login", json={"email": email, "password": PASSWORD})
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def _user_token(client: TestClient, email: str) -> str:
    _register(client, email)
    response = client.post("/v1/auth/login", json={"email": email, "password": PASSWORD})
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def _create_org(db_path, name: str, slug: str) -> uuid.UUID:
    oid = uuid.uuid4()
    with sqlite3.connect(db_path) as connection:
        connection.execute(
            "INSERT INTO organizations (id, name, slug, created_at, updated_at) VALUES (?,?,?,?,?)",
            (str(oid), name, slug, "2026-01-01T00:00:00", "2026-01-01T00:00:00"),
        )
        connection.commit()
    return oid


def _create_place(client: TestClient, token: str, **kwargs) -> dict:
    payload = {"name": "Test Mekân"}
    payload.update(kwargs)
    response = client.post("/v1/places", json=payload, headers=_headers(token))
    assert response.status_code == 201, response.text
    return response.json()


def test_create_place_requires_manage_role(client: TestClient) -> None:
    user_token = _user_token(client, "user1@example.com")
    response = client.post("/v1/places", json={"name": "X"}, headers=_headers(user_token))
    assert response.status_code == 403


def test_create_place_success(client: TestClient, db_path) -> None:
    token = _org_token(client, db_path, "org1@example.com")
    place = _create_place(client, token, city="İstanbul")
    assert place["name"] == "Test Mekân"
    assert place["city"] == "İstanbul"


def test_place_name_required(client: TestClient, db_path) -> None:
    token = _org_token(client, db_path, "org2@example.com")
    response = client.post("/v1/places", json={"name": ""}, headers=_headers(token))
    assert response.status_code == 422


def test_invalid_coordinates_rejected(client: TestClient, db_path) -> None:
    token = _org_token(client, db_path, "org3@example.com")
    response = client.post(
        "/v1/places", json={"name": "X", "latitude": 100}, headers=_headers(token)
    )
    assert response.status_code == 422


def test_multiple_entrances(client: TestClient, db_path) -> None:
    token = _org_token(client, db_path, "org4@example.com")
    place = _create_place(client, token)
    for name in ("Ana giriş", "Yan giriş"):
        response = client.post(
            f"/v1/places/{place['id']}/entrances", json={"name": name}, headers=_headers(token)
        )
        assert response.status_code == 201, response.text
    listed = client.get(f"/v1/places/{place['id']}/entrances")
    assert listed.status_code == 200
    assert len(listed.json()) == 2


def test_feature_rejects_foreign_entrance(client: TestClient, db_path) -> None:
    token = _org_token(client, db_path, "org5@example.com")
    place_a = _create_place(client, token, name="A")
    place_b = _create_place(client, token, name="B")
    entrance_b = client.post(
        f"/v1/places/{place_b['id']}/entrances", json={"name": "Giriş"}, headers=_headers(token)
    ).json()
    response = client.post(
        f"/v1/places/{place_a['id']}/features",
        json={"feature_type": "ramp", "entrance_id": entrance_b["id"]},
        headers=_headers(token),
    )
    assert response.status_code == 400


def test_feature_add_and_invalid_type(client: TestClient, db_path) -> None:
    token = _org_token(client, db_path, "org6@example.com")
    place = _create_place(client, token)
    ok = client.post(
        f"/v1/places/{place['id']}/features",
        json={"feature_type": "ramp", "status": "unknown"},
        headers=_headers(token),
    )
    assert ok.status_code == 201
    bad = client.post(
        f"/v1/places/{place['id']}/features",
        json={"feature_type": "unknown_type"},
        headers=_headers(token),
    )
    assert bad.status_code == 422


def test_evidence_defaults_pending(client: TestClient, db_path) -> None:
    org_token = _org_token(client, db_path, "org7@example.com")
    place = _create_place(client, org_token)
    user_token = _user_token(client, "user7@example.com")
    response = client.post(
        f"/v1/places/{place['id']}/evidence",
        json={"source_type": "user_report", "description": "Girişte rampa var"},
        headers=_headers(user_token),
    )
    assert response.status_code == 201, response.text
    assert response.json()["verification_status"] == "pending"


def test_unauthorized_verify_forbidden(client: TestClient, db_path) -> None:
    org_token = _org_token(client, db_path, "org8@example.com")
    place = _create_place(client, org_token)
    user_token = _user_token(client, "user8@example.com")
    evidence = client.post(
        f"/v1/places/{place['id']}/evidence",
        json={"source_type": "user_report", "description": "test"},
        headers=_headers(user_token),
    ).json()
    response = client.patch(
        f"/v1/places/evidence/{evidence['id']}/verify",
        json={"verification_status": "verified"},
        headers=_headers(user_token),
    )
    assert response.status_code == 403


def test_verified_evidence_updates_status_temporary(client: TestClient, db_path) -> None:
    org_token = _org_token(client, db_path, "org9@example.com")
    place = _create_place(client, org_token)
    feature = client.post(
        f"/v1/places/{place['id']}/features",
        json={"feature_type": "door", "status": "unknown"},
        headers=_headers(org_token),
    ).json()
    user_token = _user_token(client, "user9@example.com")
    evidence = client.post(
        f"/v1/places/{place['id']}/evidence",
        json={
            "source_type": "user_report",
            "feature_id": feature["id"],
            "description": "Geçici kapalı",
        },
        headers=_headers(user_token),
    ).json()
    verify_token = _org_token(client, db_path, "verifier9@example.com", role="city_admin")
    response = client.patch(
        f"/v1/places/evidence/{evidence['id']}/verify",
        json={"verification_status": "verified"},
        headers=_headers(verify_token),
    )
    assert response.status_code == 200
    features = client.get(f"/v1/places/{place['id']}/features").json()
    assert features[0]["status"] == "temporarily_closed"


def test_feature_unknown_without_evidence(client: TestClient, db_path) -> None:
    org_token = _org_token(client, db_path, "org10@example.com")
    place = _create_place(client, org_token)
    client.post(
        f"/v1/places/{place['id']}/features",
        json={"feature_type": "ramp"},
        headers=_headers(org_token),
    )
    features = client.get(f"/v1/places/{place['id']}/features").json()
    assert features[0]["status"] == "unknown"


def test_conflicting_evidence(client: TestClient, db_path) -> None:
    org_token = _org_token(client, db_path, "org11@example.com")
    place = _create_place(client, org_token)
    feature = client.post(
        f"/v1/places/{place['id']}/features",
        json={"feature_type": "ramp", "status": "unknown"},
        headers=_headers(org_token),
    ).json()
    user_token = _user_token(client, "user11@example.com")
    e1 = client.post(
        f"/v1/places/{place['id']}/evidence",
        json={
            "source_type": "user_report",
            "feature_id": feature["id"],
            "description": "Geçici kapalı",
        },
        headers=_headers(user_token),
    ).json()
    e2 = client.post(
        f"/v1/places/{place['id']}/evidence",
        json={
            "source_type": "user_report",
            "feature_id": feature["id"],
            "description": "Tadilat var",
        },
        headers=_headers(user_token),
    ).json()
    verifier = _org_token(client, db_path, "verifier11@example.com", role="city_admin")
    client.patch(
        f"/v1/places/evidence/{e1['id']}/verify",
        json={"verification_status": "verified"},
        headers=_headers(verifier),
    )
    client.patch(
        f"/v1/places/evidence/{e2['id']}/verify",
        json={"verification_status": "verified"},
        headers=_headers(verifier),
    )
    features = client.get(f"/v1/places/{place['id']}/features").json()
    assert features[0]["status"] == "conflicting"


def test_expired_evidence_not_current(client: TestClient, db_path) -> None:
    org_token = _org_token(client, db_path, "org12@example.com")
    place = _create_place(client, org_token)
    feature = client.post(
        f"/v1/places/{place['id']}/features",
        json={"feature_type": "ramp", "status": "unknown"},
        headers=_headers(org_token),
    ).json()
    user_token = _user_token(client, "user12@example.com")
    past = (datetime.now(UTC) - timedelta(days=10)).isoformat()
    evidence = client.post(
        f"/v1/places/{place['id']}/evidence",
        json={
            "source_type": "user_report",
            "feature_id": feature["id"],
            "description": "Geçici kapalı",
            "expires_at": past,
        },
        headers=_headers(user_token),
    ).json()
    verifier = _org_token(client, db_path, "verifier12@example.com", role="city_admin")
    client.patch(
        f"/v1/places/evidence/{evidence['id']}/verify",
        json={"verification_status": "verified"},
        headers=_headers(verifier),
    )
    features = client.get(f"/v1/places/{place['id']}/features").json()
    assert features[0]["status"] == "unknown"


def test_reconstruction_status(client: TestClient, db_path) -> None:
    org_token = _org_token(client, db_path, "org13@example.com")
    place = _create_place(client, org_token)
    feature = client.post(
        f"/v1/places/{place['id']}/features",
        json={"feature_type": "elevator", "status": "unknown"},
        headers=_headers(org_token),
    ).json()
    user_token = _user_token(client, "user13@example.com")
    evidence = client.post(
        f"/v1/places/{place['id']}/evidence",
        json={
            "source_type": "user_report",
            "feature_id": feature["id"],
            "description": "Tadilat sürüyor",
        },
        headers=_headers(user_token),
    ).json()
    verifier = _org_token(client, db_path, "verifier13@example.com", role="city_admin")
    client.patch(
        f"/v1/places/evidence/{evidence['id']}/verify",
        json={"verification_status": "verified"},
        headers=_headers(verifier),
    )
    features = client.get(f"/v1/places/{place['id']}/features").json()
    assert features[0]["status"] == "under_reconstruction"


def test_status_history_recorded(client: TestClient, db_path) -> None:
    org_token = _org_token(client, db_path, "org14@example.com")
    place = _create_place(client, org_token)
    feature = client.post(
        f"/v1/places/{place['id']}/features",
        json={"feature_type": "door", "status": "unknown"},
        headers=_headers(org_token),
    ).json()
    user_token = _user_token(client, "user14@example.com")
    evidence = client.post(
        f"/v1/places/{place['id']}/evidence",
        json={
            "source_type": "user_report",
            "feature_id": feature["id"],
            "description": "Geçici kapalı",
        },
        headers=_headers(user_token),
    ).json()
    verifier = _org_token(client, db_path, "verifier14@example.com", role="city_admin")
    client.patch(
        f"/v1/places/evidence/{evidence['id']}/verify",
        json={"verification_status": "verified"},
        headers=_headers(verifier),
    )
    history = client.get(f"/v1/places/{place['id']}/history")
    assert history.status_code == 200
    assert len(history.json()) >= 1


def test_tenant_isolation(client: TestClient, db_path) -> None:
    org_a = _create_org(db_path, "Org A", "org-a")
    org_b = _create_org(db_path, "Org B", "org-b")
    token_a = _org_token(client, db_path, "orga@example.com", org_id=org_a)
    token_b = _org_token(client, db_path, "orgb@example.com", org_id=org_b)
    place = _create_place(client, token_a)
    # org B tries to update org A's place
    response = client.patch(
        f"/v1/places/{place['id']}", json={"name": "Hacked"}, headers=_headers(token_b)
    )
    assert response.status_code == 403


def test_public_place_response_has_no_private_fields(client: TestClient, db_path) -> None:
    org_token = _org_token(client, db_path, "org15@example.com")
    place = _create_place(client, org_token)
    response = client.get(f"/v1/places/{place['id']}")
    assert response.status_code == 200
    body = response.json()
    assert "submitted_by" not in body
    assert "verified_by" not in body


def test_report_endpoint_sets_user_report(client: TestClient, db_path) -> None:
    org_token = _org_token(client, db_path, "org16@example.com")
    place = _create_place(client, org_token)
    user_token = _user_token(client, "user16@example.com")
    response = client.post(
        f"/v1/places/{place['id']}/reports",
        json={"source_type": "official", "description": "sorun var"},
        headers=_headers(user_token),
    )
    assert response.status_code == 201
    assert response.json()["source_type"] == "user_report"



def test_org_admin_cannot_create_place_for_another_org(client: TestClient, db_path) -> None:
    org_a = _create_org(db_path, "Org A create", "org-a-create")
    org_b = _create_org(db_path, "Org B create", "org-b-create")
    token = _org_token(client, db_path, "org-create@example.com", org_id=org_a)
    response = client.post(
        "/v1/places",
        json={"name": "Yetkisiz", "organization_id": str(org_b)},
        headers=_headers(token),
    )
    assert response.status_code == 403


def test_org_admin_cannot_verify_another_org_evidence(client: TestClient, db_path) -> None:
    org_a = _create_org(db_path, "Org A verify", "org-a-verify")
    org_b = _create_org(db_path, "Org B verify", "org-b-verify")
    owner_token = _org_token(client, db_path, "owner-a@example.com", org_id=org_a)
    place = _create_place(client, owner_token)
    user_token = _user_token(client, "submitter-a@example.com")
    evidence = client.post(
        f"/v1/places/{place['id']}/evidence",
        json={"source_type": "user_report", "description": "Rampa var"},
        headers=_headers(user_token),
    ).json()
    verifier_token = _org_token(
        client, db_path, "verifier-b@example.com", role="org_admin", org_id=org_b
    )
    response = client.patch(
        f"/v1/places/evidence/{evidence['id']}/verify",
        json={"verification_status": "verified"},
        headers=_headers(verifier_token),
    )
    assert response.status_code == 403


def test_evidence_response_does_not_expose_user_ids(client: TestClient, db_path) -> None:
    owner_token = _org_token(client, db_path, "evidence-owner@example.com")
    place = _create_place(client, owner_token)
    user_token = _user_token(client, "evidence-author@example.com")
    response = client.post(
        f"/v1/places/{place['id']}/evidence",
        json={"source_type": "user_report", "description": "Giriş bilgisi"},
        headers=_headers(user_token),
    )
    assert response.status_code == 201
    assert "submitted_by" not in response.json()
    assert "verified_by" not in response.json()


def test_rejected_evidence_recomputes_feature_status(client: TestClient, db_path) -> None:
    owner_token = _org_token(client, db_path, "rejected-owner@example.com")
    place = _create_place(client, owner_token)
    feature = client.post(
        f"/v1/places/{place['id']}/features",
        json={"feature_type": "ramp", "status": "unknown"},
        headers=_headers(owner_token),
    ).json()
    user_token = _user_token(client, "rejected-author@example.com")
    evidence = client.post(
        f"/v1/places/{place['id']}/evidence",
        json={
            "source_type": "user_report",
            "feature_id": feature["id"],
            "description": "Geçici kapalı",
        },
        headers=_headers(user_token),
    ).json()
    verifier = _org_token(client, db_path, "rejected-verifier@example.com", role="city_admin")
    verified = client.patch(
        f"/v1/places/evidence/{evidence['id']}/verify",
        json={"verification_status": "verified"},
        headers=_headers(verifier),
    )
    assert verified.status_code == 200
    rejected = client.patch(
        f"/v1/places/evidence/{evidence['id']}/verify",
        json={"verification_status": "rejected", "reason": "Kanıt yetersiz"},
        headers=_headers(verifier),
    )
    assert rejected.status_code == 200
    features = client.get(f"/v1/places/{place['id']}/features").json()
    assert features[0]["status"] == "unknown"


def test_public_lists_hide_private_or_inactive_records(client: TestClient, db_path) -> None:
    owner_token = _org_token(client, db_path, "public-list-owner@example.com")
    place = _create_place(client, owner_token)
    public_entry = client.post(
        f"/v1/places/{place['id']}/entrances",
        json={"name": "Açık giriş", "is_public": True},
        headers=_headers(owner_token),
    ).json()
    client.post(
        f"/v1/places/{place['id']}/entrances",
        json={"name": "Özel giriş", "is_public": False},
        headers=_headers(owner_token),
    )
    hidden_entry = client.post(
        f"/v1/places/{place['id']}/entrances",
        json={"name": "Pasif giriş"},
        headers=_headers(owner_token),
    ).json()
    client.patch(
        f"/v1/places/entrances/{hidden_entry['id']}",
        json={"is_active": False},
        headers=_headers(owner_token),
    )
    listed = client.get(f"/v1/places/{place['id']}/entrances")
    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()] == [public_entry["id"]]



def test_org_admin_cannot_manage_unassigned_global_place(client: TestClient, db_path) -> None:
    city_token = _org_token(client, db_path, "global-city@example.com", role="city_admin")
    global_place = _create_place(client, city_token)
    org_token = _org_token(client, db_path, "global-org@example.com")
    response = client.patch(
        f"/v1/places/{global_place['id']}",
        json={"name": "Yetkisiz değişiklik"},
        headers=_headers(org_token),
    )
    assert response.status_code == 403



def test_places_migration_creates_expected_tables(db_path) -> None:
    expected = {
        "organizations",
        "places",
        "place_entrances",
        "access_features",
        "evidence_records",
        "access_status_history",
    }
    with sqlite3.connect(db_path) as connection:
        rows = connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
    actual = {row[0] for row in rows}
    assert expected.issubset(actual)
