"""Test yardımcıları."""

from fastapi.testclient import TestClient

PASSWORD = "GucluParola123"


def register(client: TestClient, email: str = "ayse@example.com") -> None:
    response = client.post("/v1/auth/register", json={"email": email, "password": PASSWORD})
    assert response.status_code == 201, response.text


def login(
    client: TestClient,
    email: str = "ayse@example.com",
    password: str = PASSWORD,
    device: str | None = None,
) -> dict[str, str]:
    headers = {"X-Device-Name": device} if device else None
    response = client.post(
        "/v1/auth/login", json={"email": email, "password": password}, headers=headers
    )
    assert response.status_code == 200, response.text
    body: dict[str, str] = response.json()
    return body


def auth_header(tokens: dict[str, str]) -> dict[str, str]:
    return {"Authorization": f"Bearer {tokens['access_token']}"}


def new_user(client: TestClient, email: str = "ayse@example.com") -> dict[str, str]:
    register(client, email)
    return login(client, email)
