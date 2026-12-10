"""LLM intent adapter: explicit consent, strict schema and safe clarification."""

import json

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError

from app.core.config import settings
from app.modules.agent import llm
from app.modules.agent.schemas import AgentIntent, AgentInterpretationOut
from tests.helpers import auth_header, new_user


def test_intent_schema_rejects_tool_execution_fields() -> None:
    with pytest.raises(ValidationError):
        AgentIntent.model_validate(
            {"goal": "find_places", "query": "hastane", "tool": "delete_all"}
        )


@pytest.mark.asyncio
async def test_model_adapter_parses_structured_intent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "agent_model_base_url", "https://model.example/v1")
    monkeypatch.setattr(settings, "agent_model_api_key", SecretStr("test-only-key"))
    monkeypatch.setattr(settings, "agent_model_name", "test-model")

    async def fake_completion(message: str, locale: str) -> str:
        assert message == "Eve yakın hastane bul"
        assert locale == "tr"
        return json.dumps(
            {
                "goal": "find_places",
                "query": "hastane",
            }
        )

    monkeypatch.setattr(llm, "_post_chat_completion", fake_completion)
    result = await llm.interpret_message("Eve yakın hastane bul", "tr")
    assert result.model_backed is True
    assert result.intent.goal == "find_places"
    assert result.intent.query == "hastane"
    assert result.needs_clarification is False


@pytest.mark.asyncio
async def test_model_adapter_requests_missing_route_information(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_completion(message: str, locale: str) -> str:
        return json.dumps({"goal": "plan_route"})

    monkeypatch.setattr(llm, "_post_chat_completion", fake_completion)
    result = await llm.interpret_message("Bana rota hazırla", "tr")
    assert result.needs_clarification is True
    assert result.clarification_question


@pytest.mark.asyncio
async def test_model_adapter_fails_closed_without_provider_configuration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "agent_model_base_url", None)
    monkeypatch.setattr(settings, "agent_model_api_key", None)
    monkeypatch.setattr(settings, "agent_model_name", None)
    with pytest.raises(llm.AgentModelError) as error:
        await llm._post_chat_completion("test", "tr")
    assert error.value.status_code == 503


def test_interpret_endpoint_requires_explicit_external_model_consent(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    tokens = new_user(client, "agent-llm-consent@example.com")

    async def must_not_call(message: str, locale: str) -> AgentInterpretationOut:
        raise AssertionError("Model must not be called without consent.")

    monkeypatch.setattr(llm, "interpret_message", must_not_call)
    response = client.post(
        "/v1/agent/interpret",
        json={"message": "Yakınımdaki hastaneyi bul", "locale": "tr"},
        headers=auth_header(tokens),
    )
    assert response.status_code == 403


def test_interpret_endpoint_returns_reviewable_intent_after_consent(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    tokens = new_user(client, "agent-llm-approved@example.com")

    async def fake_interpret(message: str, locale: str) -> AgentInterpretationOut:
        assert message == "Yakınımdaki hastaneyi bul"
        assert locale == "tr"
        return AgentInterpretationOut(
            intent=AgentIntent(goal="find_places", query="hastane"),
            needs_clarification=False,
        )

    monkeypatch.setattr(llm, "interpret_message", fake_interpret)
    response = client.post(
        "/v1/agent/interpret",
        json={
            "message": "Yakınımdaki hastaneyi bul",
            "locale": "tr",
            "model_consent_granted": True,
        },
        headers=auth_header(tokens),
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["model_backed"] is True
    assert body["intent"]["goal"] == "find_places"
    assert body["intent"]["query"] == "hastane"
