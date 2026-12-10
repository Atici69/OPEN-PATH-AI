"""Kurum oluşturma, üyelik ve tenant izolasyonu testleri."""

import sqlite3
from pathlib import Path

from fastapi.testclient import TestClient

from tests.helpers import auth_header, login, new_user


def make_platform_admin(db_path: Path, email: str) -> None:
    with sqlite3.connect(db_path) as connection:
        connection.execute(
            "UPDATE users SET role = 'platform_admin' WHERE email = ?", (email,)
        )
        connection.commit()


def create_organization(
    client: TestClient,
    admin_tokens: dict[str, str],
    name: str,
    slug: str,
    admin_email: str,
):
    return client.post(
        "/v1/admin/organizations",
        json={"name": name, "slug": slug, "admin_email": admin_email},
        headers=auth_header(admin_tokens),
    )


def test_platform_admin_creates_organization_and_assigns_initial_admin(
    client: TestClient, db_path: Path
) -> None:
    new_user(client, "platform@example.com")
    new_user(client, "owner@example.com")
    make_platform_admin(db_path, "platform@example.com")
    platform_tokens = login(client, "platform@example.com")

    response = create_organization(
        client, platform_tokens, "Erişilebilir Kent", "erisilebilir-kent", "owner@example.com"
    )
    assert response.status_code == 201, response.text
    assert response.json()["slug"] == "erisilebilir-kent"

    owner_tokens = login(client, "owner@example.com")
    mine = client.get("/v1/organizations/me", headers=auth_header(owner_tokens))
    assert mine.status_code == 200
    assert mine.json()["id"] == response.json()["id"]
    assert client.get(
        "/v1/admin/organizations", headers=auth_header(platform_tokens)
    ).status_code == 200


def test_org_admin_can_add_list_and_remove_staff(
    client: TestClient, db_path: Path
) -> None:
    new_user(client, "platform@example.com")
    new_user(client, "owner@example.com")
    new_user(client, "staff@example.com")
    make_platform_admin(db_path, "platform@example.com")
    platform_tokens = login(client, "platform@example.com")
    created = create_organization(
        client, platform_tokens, "Kent Kurumu", "kent-kurumu", "owner@example.com"
    )
    assert created.status_code == 201, created.text
    owner_tokens = login(client, "owner@example.com")

    added = client.post(
        "/v1/organizations/me/members",
        json={"email": "staff@example.com"},
        headers=auth_header(owner_tokens),
    )
    assert added.status_code == 201, added.text
    assert added.json()["role"] == "org_staff"

    members = client.get(
        "/v1/organizations/me/members", headers=auth_header(owner_tokens)
    )
    assert members.status_code == 200
    assert {item["email"] for item in members.json()} == {
        "owner@example.com",
        "staff@example.com",
    }

    removed = client.delete(
        f"/v1/organizations/me/members/{added.json()['id']}",
        headers=auth_header(owner_tokens),
    )
    assert removed.status_code == 200
    staff_tokens = login(client, "staff@example.com")
    assert client.get(
        "/v1/organizations/me", headers=auth_header(staff_tokens)
    ).status_code == 403


def test_org_admin_cannot_add_member_from_another_organization(
    client: TestClient, db_path: Path
) -> None:
    for email in (
        "platform@example.com",
        "owner-a@example.com",
        "owner-b@example.com",
        "staff-b@example.com",
    ):
        new_user(client, email)
    make_platform_admin(db_path, "platform@example.com")
    platform_tokens = login(client, "platform@example.com")
    assert create_organization(
        client, platform_tokens, "Kurum A", "kurum-a", "owner-a@example.com"
    ).status_code == 201
    assert create_organization(
        client, platform_tokens, "Kurum B", "kurum-b", "owner-b@example.com"
    ).status_code == 201

    owner_b_tokens = login(client, "owner-b@example.com")
    added = client.post(
        "/v1/organizations/me/members",
        json={"email": "staff-b@example.com"},
        headers=auth_header(owner_b_tokens),
    )
    assert added.status_code == 201

    owner_a_tokens = login(client, "owner-a@example.com")
    denied = client.post(
        "/v1/organizations/me/members",
        json={"email": "staff-b@example.com"},
        headers=auth_header(owner_a_tokens),
    )
    assert denied.status_code == 409


def test_org_staff_cannot_manage_members_or_promote_themselves(
    client: TestClient, db_path: Path
) -> None:
    for email in ("platform@example.com", "owner@example.com", "staff@example.com"):
        new_user(client, email)
    make_platform_admin(db_path, "platform@example.com")
    platform_tokens = login(client, "platform@example.com")
    assert create_organization(
        client, platform_tokens, "Test Kurumu", "test-kurumu", "owner@example.com"
    ).status_code == 201
    owner_tokens = login(client, "owner@example.com")
    added = client.post(
        "/v1/organizations/me/members",
        json={"email": "staff@example.com"},
        headers=auth_header(owner_tokens),
    )
    assert added.status_code == 201
    staff_tokens = login(client, "staff@example.com")

    denied = client.post(
        "/v1/organizations/me/members",
        json={"email": "owner@example.com"},
        headers=auth_header(staff_tokens),
    )
    assert denied.status_code == 403
    assert client.delete(
        f"/v1/organizations/me/members/{added.json()['id']}",
        headers=auth_header(owner_tokens),
    ).status_code == 200


def test_non_admin_cannot_create_organization(
    client: TestClient,
) -> None:
    tokens = new_user(client, "ordinary@example.com")
    response = client.post(
        "/v1/admin/organizations",
        json={
            "name": "Yetkisiz Kurum",
            "slug": "yetkisiz-kurum",
            "admin_email": "ordinary@example.com",
        },
        headers=auth_header(tokens),
    )
    assert response.status_code == 403
