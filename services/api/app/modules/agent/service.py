"""Kısıtlı ve denetlenebilir ajan planlayıcısı.

Bu sürüm bir LLM çağırmaz ve araç çalıştırmaz. Yapılandırılmış kullanıcı hedefini
izin listesine göre eylem önerisine dönüştürür.
"""

import uuid

from app.modules.agent.registry import get_tool, list_tools
from app.modules.agent.schemas import (
    AgentGoal,
    AgentPlanActionOut,
    AgentPlanOut,
    AgentPlanRequest,
    AgentToolName,
    AgentToolOut,
    PlanStatus,
)


def tool_catalog() -> list[AgentToolOut]:
    return [
        AgentToolOut(
            name=tool.name,
            specialist=tool.specialist,
            description=tool.description,
            available=tool.available,
            read_only=tool.read_only,
            requires_user_consent=tool.requires_user_consent,
            requires_human_approval=tool.requires_human_approval,
        )
        for tool in list_tools()
    ]


def _status(
    *,
    available: bool,
    requires_consent: bool,
    consent_granted: bool,
    requires_human_approval: bool,
) -> PlanStatus:
    if not available:
        return "unavailable"
    if requires_consent and not consent_granted:
        return "awaiting_consent"
    if requires_human_approval:
        return "awaiting_human_approval"
    return "proposed"


def create_plan(payload: AgentPlanRequest) -> AgentPlanOut:
    goal_to_tool: dict[AgentGoal, AgentToolName] = {
        "find_places": "places.search",
        "plan_route": "routes.plan",
        "report_barrier": "barriers.report",
        "contact_provider": "providers.contact",
    }
    goal_tool = goal_to_tool[payload.goal]
    tool = get_tool(goal_tool)
    status = _status(
        available=tool.available,
        requires_consent=tool.requires_user_consent,
        consent_granted=payload.consent_granted,
        requires_human_approval=tool.requires_human_approval,
    )

    summaries = {
        "find_places": f"'{payload.query}' araması için kayıtlı mekân verileri incelenecek.",
        "plan_route": "Başlangıç ve hedef koordinatları için rota önerisi hazırlanacak.",
        "report_barrier": "Belirtilen mekândaki erişim engeli bildirimi hazırlanacak.",
        "contact_provider": "Hizmet sağlayıcıyla iletişim talebi hazırlanacak.",
    }
    messages = {
        "tr": "Plan hazırlandı; hiçbir araç veya dış hizmet henüz çalıştırılmadı.",
        "en": "The plan is ready; no tool or external service has been executed.",
        "ar": "الخطة جاهزة؛ لم يتم تشغيل أي أداة أو خدمة خارجية.",
    }
    return AgentPlanOut(
        plan_id=uuid.uuid4(),
        goal=payload.goal,
        user_message=messages[payload.locale],
        actions=[
            AgentPlanActionOut(
                tool=tool.name,
                specialist=tool.specialist,
                status=status,
                summary=summaries[payload.goal],
                requires_user_consent=tool.requires_user_consent,
                consent_granted=payload.consent_granted,
                requires_human_approval=tool.requires_human_approval,
            )
        ],
        safety_notice=(
            "Planlama çekirdeği deterministiktir; LLM kullanılmaz. "
            "Bu uç yalnızca öneri üretir, veri değiştirmez, rota kaydetmez ve "
            "üçüncü taraflarla iletişim kurmaz. Erişilebilirlik bilgisi doğrulanmamışsa "
            "doğrulanmış gibi sunulamaz."
        ),
    )
