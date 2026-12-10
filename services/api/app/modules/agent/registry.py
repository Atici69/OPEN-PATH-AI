"""Ajanın erişebileceği araçların açık izin listesi."""

from dataclasses import dataclass

from app.modules.agent.schemas import AgentSpecialist, AgentToolName


@dataclass(frozen=True, slots=True)
class ToolDefinition:
    name: AgentToolName
    specialist: AgentSpecialist
    description: str
    available: bool
    read_only: bool
    requires_user_consent: bool
    requires_human_approval: bool


TOOL_REGISTRY: dict[AgentToolName, ToolDefinition] = {
    "places.search": ToolDefinition(
        name="places.search",
        specialist="accessibility_discovery",
        description="Kayıtlı mekânları ve erişilebilirlik bilgilerini arar.",
        available=True,
        read_only=True,
        requires_user_consent=False,
        requires_human_approval=False,
    ),
    "routes.plan": ToolDefinition(
        name="routes.plan",
        specialist="mobility_planning",
        description="Kullanıcının verdiği başlangıç ve hedef için rota önerisi hazırlar.",
        available=True,
        read_only=False,
        requires_user_consent=True,
        requires_human_approval=False,
    ),
    "barriers.report": ToolDefinition(
        name="barriers.report",
        specialist="barrier_intelligence",
        description="Kullanıcının bildirdiği erişim engelini kayıt altına alır.",
        available=True,
        read_only=False,
        requires_user_consent=True,
        requires_human_approval=False,
    ),
    "providers.contact": ToolDefinition(
        name="providers.contact",
        specialist="service_coordination",
        description="Onaylı hizmet sağlayıcıyla kullanıcı adına iletişim kurar.",
        available=False,
        read_only=False,
        requires_user_consent=True,
        requires_human_approval=True,
    ),
}


def list_tools() -> list[ToolDefinition]:
    """Yalnızca kodda tanımlı izinli araçları döndürür."""
    return list(TOOL_REGISTRY.values())


def get_tool(name: AgentToolName) -> ToolDefinition:
    """İzin listesi dışındaki bir araç adı hiçbir zaman çalıştırılamaz."""
    return TOOL_REGISTRY[name]
