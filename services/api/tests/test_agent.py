"""Ajan planlama çekirdeği: izin listesi, rıza ve yan etki sınırları."""

import pytest
from fastapi.testclient import TestClient

from app.modules.agent.registry import get_tool
from app.modules.agent.schemas import AgentPlanRequest
from app.modules.agent.service import create_plan
from tests.helpers import auth_header, new_user


def test_tool_registry_contains_only_declared_tools() -> None:
    assert set(
        [
            "places.search",
            "routes.plan",
            "barriers.report",
            "providers.contact",
        ]
    ) == set(get_tool(name).name for name in [
        "places.search",
        "routes.plan",
        "barriers.report",
        "providers.contact",
    ])


def test_route_plan_waits_for_user_consent_and_does_not_execute() -> None:
    payload = AgentPlanRequest.model_validate(
        {
            "goal": "plan_route",
            "origin": {"latitude": 41.0, "longitude": 29.0},
            "destination": {"latitude": 41.01, "longitude": 29.01},
        }
    )
    plan = create_plan(payload)
    assert plan.actions[0].status == "awaiting_consent"
    assert plan.execution_performed is False
    assert plan.actions[0].execution_performed is False
    assert plan.model_backed is False


def test_explicit_barrier_consent_changes_plan_status_only() -> None:
    payload = AgentPlanRequest.model_validate(
        {
            "goal": "report_barrier",
            "place_id": "8d7a6c2a-4a56-4c3c-9d35-8e4c3fcdab01",
            "barrier_type": "broken_elevator",
            "consent_granted": True,
        }
    )
    plan = create_plan(payload)
    assert plan.actions[0].status == "proposed"
    assert plan.actions[0].consent_granted is True
    assert plan.execution_performed is False


def test_provider_contact_is_unavailable_and_requires_human_approval() -> None:
    payload = AgentPlanRequest.model_validate(
        {
            "goal": "contact_provider",
            "provider_reference": "provider-123",
            "consent_granted": True,
        }
    )
    plan = create_plan(payload)
    assert plan.actions[0].status == "unavailable"
    assert plan.actions[0].requires_human_approval is True
    assert plan.execution_performed is False


def test_plan_rejects_missing_route_coordinates() -> None:
    with pytest.raises(ValueError):
        AgentPlanRequest.model_validate({"goal": "plan_route"})


def test_agent_endpoints_require_authentication(client: TestClient) -> None:
    assert client.get("/v1/agent/tools").status_code == 401
    assert client.post("/v1/agent/plan", json={"goal": "find_places"}).status_code == 401


def test_authenticated_user_can_request_a_plan(client: TestClient) -> None:
    tokens = new_user(client, "agent-user@example.com")
    response = client.post(
        "/v1/agent/plan",
        json={"goal": "find_places", "query": "hastane", "locale": "tr"},
        headers=auth_header(tokens),
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["model_backed"] is False
    assert body["execution_performed"] is False
    assert body["actions"][0]["tool"] == "places.search"
    assert body["actions"][0]["status"] == "proposed"
