"""OpenAI-uyumlu model adaptörü; yalnızca niyet JSON'u üretir, araç çağıramaz."""

from __future__ import annotations

import json
from typing import Any

import httpx
from pydantic import ValidationError

from app.core.config import settings
from app.modules.agent.schemas import AgentIntent, AgentInterpretationOut


class AgentModelError(Exception):
    def __init__(self, message: str, status_code: int = 503) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


SYSTEM_PROMPT = """You are the intent parser for OPEN PATH AI, an accessibility and mobility\nassistant.
Return exactly one JSON object and no markdown.
Never call tools, execute actions, claim that a place is accessible, or grant user consent.
Never invent coordinates, addresses, providers, place IDs, or accessibility facts.
Extract only information explicitly present in the user's message.
Allowed goal values: find_places, plan_route, report_barrier, contact_provider, or null.
Allowed barrier_type values: stairs, broken_elevator, broken_ramp, closed_entrance,
construction, temporary_closure, other, or null.
Allowed JSON keys only:
goal, query, origin_text, destination_text, place_reference, barrier_type,
description, provider_reference.
Never output coordinates, database IDs, profile IDs, or tool identifiers.
Use origin_text, destination_text and place_reference only for literal place names
or address descriptions stated by the user. Use null when unknown.
Do not output tool names, consent flags, execution instructions, or extra keys.
"""


async def _post_chat_completion(message: str, locale: str) -> str:
    base_url = settings.agent_model_base_url
    api_key = settings.agent_model_api_key
    model_name = settings.agent_model_name
    if (
        not base_url
        or api_key is None
        or not api_key.get_secret_value()
        or not model_name
    ):
        raise AgentModelError("Ajan modeli yapılandırılmamış.", 503)

    url = f"{base_url.rstrip('/')}/chat/completions"
    headers = {"Authorization": f"Bearer {api_key.get_secret_value()}"}
    body: dict[str, Any] = {
        "model": model_name,
        "temperature": 0,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"Locale: {locale}\nUser request: {message}",
            },
        ],
    }
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(settings.agent_model_timeout_seconds)
        ) as client:
            response = await client.post(url, headers=headers, json=body)
            response.raise_for_status()
            data = response.json()
        choices = data.get("choices")
        if not isinstance(choices, list) or not choices:
            raise ValueError("Model yanıtında choices alanı yok.")
        first = choices[0]
        if not isinstance(first, dict):
            raise ValueError("Model yanıt biçimi geçersiz.")
        message_data = first.get("message")
        if not isinstance(message_data, dict):
            raise ValueError("Model mesajı bulunamadı.")
        content = message_data.get("content")
        if not isinstance(content, str):
            raise ValueError("Model JSON metni döndürmedi.")
        return content
    except (httpx.HTTPError, ValueError, TypeError, KeyError) as error:
        raise AgentModelError(
            "Ajan modeli şu anda güvenilir bir yanıt veremedi.", 502
        ) from error


def _clarification(intent: AgentIntent) -> str | None:
    if intent.goal is None:
        return "Hangi konuda yardım istediğinizi netleştirir misiniz?"
    if intent.goal == "find_places" and not intent.query:
        return "Hangi tür mekânı veya hangi yeri arıyorsunuz?"
    if intent.goal == "plan_route" and (
        not intent.origin_text or not intent.destination_text
    ):
        return "Başlangıç ve hedef konumunu paylaşır mısınız?"
    if intent.goal == "plan_route":
        return (\n            "Başlangıç ve hedefi haritada seçip doğrular mısınız? "\n            "Metin henüz koordinata çevrilmedi."\n        )
    if intent.goal == "report_barrier" and intent.barrier_type is None:
        return "Hangi erişim engelini bildirmek istiyorsunuz?"
    if intent.goal == "report_barrier" and not intent.place_reference:
        return "Engelin bulunduğu mekânı belirtir misiniz?"
    if intent.goal == "report_barrier":
        return "Engelin bulunduğu mekânı haritada seçip doğrular mısınız?"
    if intent.goal == "contact_provider" and not intent.provider_reference:
        return "Hangi hizmet sağlayıcıyla iletişim kurulmasını istiyorsunuz?"
    return None


async def interpret_message(
    message: str, locale: str
) -> AgentInterpretationOut:
    raw = await _post_chat_completion(message, locale)
    try:
        parsed = json.loads(raw)
        intent = AgentIntent.model_validate(parsed)
    except (json.JSONDecodeError, ValidationError) as error:
        raise AgentModelError(
            "Ajan modeli izin verilen görev biçiminde yanıt vermedi.", 502
        ) from error

    question = _clarification(intent)
    return AgentInterpretationOut(
        intent=intent,
        needs_clarification=question is not None,
        clarification_question=question,
    )
