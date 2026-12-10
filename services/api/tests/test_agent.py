"""Ajan planı, rıza kapısı, gerçek araç yürütme ve kullanıcı izolasyonu."""

from fastapi.testclient import TestClient

from app.modules.agent.registry import list_tools
from tests.helpers import auth_header, new_user


def test_tool_registry_contains_only_declared_tools() -> None:
    assert {tool.name for tool in list_tools()} == {
        "places.search",
        "routes.plan",
        "barriers.report",
        "providers.contact",
    }


def test_agent_endpoints_require_authentication(client: TestClient) -> None:
    assert client.get("/v1/agent/tools").status_code == 401
    assert client.get("/v1/agent/runs").status_code == 401
    assert client.post(
        "/v1/agent/interpret",
        json={"message": "Yakınımdaki hastaneyi bul"},
    ).status_code == 401
    assert client.post(
        "/v1/agent/plan",
        json={"goal": "find_places", "query": "metro"},
    ).status_code == 401


def test_authenticated_user_can_execute_read_only_place_search(
    client: TestClient,
) -> None:
    tokens = new_user(client, "agent-search@example.com")
    headers = auth_header(tokens)
    planned = client.post(
        "/v1/agent/plan",
        json={"goal": "find_places", "query": "erişilebilir hastane", "locale": "tr"},
        headers=headers,
    )
    assert planned.status_code == 201, planned.text
    plan = planned.json()
    assert plan["model_backed"] is False
    assert plan["execution_performed"] is False
    assert plan["actions"][0]["tool"] == "places.search"
    assert plan["actions"][0]["status"] == "proposed"

    executed = client.post(
        f"/v1/agent/runs/{plan['plan_id']}/execute",
        json={"consent_granted": False},
        headers=headers,
    )
    assert executed.status_code == 200, executed.text
    body = executed.json()
    assert body["status"] == "completed"
    assert body["execution_performed"] is True
    assert body["consent_recorded"] is False
    assert body["result"]["total"] == 0

    history = client.get("/v1/agent/runs", headers=headers)
    assert history.status_code == 200
    assert history.json()[0]["status"] == "completed"


def test_route_execution_requires_separate_explicit_consent(
    client: TestClient,
) -> None:
    tokens = new_user(client, "agent-route@example.com")
    headers = auth_header(tokens)
    planned = client.post(
        "/v1/agent/plan",
        json={
            "goal": "plan_route",
            "origin": {"latitude": 41.0, "longitude": 29.0},
            "destination": {"latitude": 41.01, "longitude": 29.01},
        },
        headers=headers,
    )
    assert planned.status_code == 201, planned.text
    plan_id = planned.json()["plan_id"]
    assert planned.json()["actions"][0]["status"] == "awaiting_consent"

    denied = client.post(
        f"/v1/agent/runs/{plan_id}/execute",
        json={"consent_granted": False},
        headers=headers,
    )
    assert denied.status_code == 403

    executed = client.post(
        f"/v1/agent/runs/{plan_id}/execute",
        json={"consent_granted": True},
        headers=headers,
    )
    assert executed.status_code == 200, executed.text
    assert executed.json()["status"] == "completed"
    assert executed.json()["consent_recorded"] is True
    assert executed.json()["result"]["route_id"]


def test_barrier_report_requires_consent_and_creates_real_report(
    client: TestClient,
) -> None:
    tokens = new_user(client, "agent-barrier@example.com")
    headers = auth_header(tokens)
    planned = client.post(
        "/v1/agent/plan",
        json={
            "goal": "report_barrier",
            "latitude": 41.0,
            "longitude": 29.0,
            "barrier_type": "broken_elevator",
            "description": "Asansör hizmet dışı.",
        },
        headers=headers,
    )
    assert planned.status_code == 201, planned.text
    plan_id = planned.json()["plan_id"]

    denied = client.post(
        f"/v1/agent/runs/{plan_id}/execute",
        json={"consent_granted": False},
        headers=headers,
    )
    assert denied.status_code == 403

    executed = client.post(
        f"/v1/agent/runs/{plan_id}/execute",
        json={"consent_granted": True},
        headers=headers,
    )
    assert executed.status_code == 200, executed.text
    assert executed.json()["status"] == "completed"
    assert executed.json()["result"]["barrier_type"] == "broken_elevator"
    assert executed.json()["result"]["status"] == "active"


def test_provider_contact_remains_unavailable(client: TestClient) -> None:
    tokens = new_user(client, "agent-provider@example.com")
    headers = auth_header(tokens)
    planned = client.post(
        "/v1/agent/plan",
        json={
            "goal": "contact_provider",
            "provider_reference": "provider-123",
        },
        headers=headers,
    )
    assert planned.status_code == 201, planned.text
    executed = client.post(
        f"/v1/agent/runs/{planned.json()['plan_id']}/execute",
        json={"consent_granted": True},
        headers=headers,
    )
    assert executed.status_code == 200
    assert executed.json()["status"] == "unavailable"
    assert executed.json()["execution_performed"] is False


def test_agent_plan_cannot_be_executed_by_another_user(client: TestClient) -> None:
    owner_tokens = new_user(client, "agent-owner@example.com")
    other_tokens = new_user(client, "agent-other@example.com")
    planned = client.post(
        "/v1/agent/plan",
        json={"goal": "find_places", "query": "metro"},
        headers=auth_header(owner_tokens),
    )
    assert planned.status_code == 201
    denied = client.post(
        f"/v1/agent/runs/{planned.json()['plan_id']}/execute",
        json={},
        headers=auth_header(other_tokens),
    )
    assert denied.status_code == 404


def test_completed_agent_plan_cannot_be_executed_twice(client: TestClient) -> None:
    tokens = new_user(client, "agent-once@example.com")
    headers = auth_header(tokens)
    planned = client.post(
        "/v1/agent/plan",
        json={"goal": "find_places", "query": "metro"},
        headers=headers,
    )
    plan_id = planned.json()["plan_id"]
    first = client.post(f"/v1/agent/runs/{plan_id}/execute", json={}, headers=headers)
    assert first.status_code == 200
    second = client.post(f"/v1/agent/runs/{plan_id}/execute", json={}, headers=headers)
    assert second.status_code == 409


def test_agent_plan_validates_required_route_coordinates(client: TestClient) -> None:
    tokens = new_user(client, "agent-invalid@example.com")
    response = client.post(
        "/v1/agent/plan",
        json={"goal": "plan_route"},
        headers=auth_header(tokens),
    )
    assert response.status_code == 422
