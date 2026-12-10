"""Ajan planlama ve araç yürütme API şemaları."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

AgentGoal = Literal["find_places", "plan_route", "report_barrier", "contact_provider"]
AgentToolName = Literal[
    "places.search",
    "routes.plan",
    "barriers.report",
    "providers.contact",
]
AgentSpecialist = Literal[
    "accessibility_discovery",
    "mobility_planning",
    "barrier_intelligence",
    "service_coordination",
]
PlanStatus = Literal[
    "proposed",
    "awaiting_consent",
    "awaiting_human_approval",
    "unavailable",
]


class Coordinate(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class AgentPlanRequest(BaseModel):
    goal: AgentGoal
    locale: Literal["tr", "en", "ar"] = "tr"
    query: str | None = Field(default=None, min_length=2, max_length=200)
    origin: Coordinate | None = None
    destination: Coordinate | None = None
    profile_id: uuid.UUID | None = None
    place_id: uuid.UUID | None = None
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    barrier_type: Literal[
        "stairs",
        "broken_elevator",
        "broken_ramp",
        "closed_entrance",
        "construction",
        "temporary_closure",
        "other",
    ] | None = None
    description: str | None = Field(default=None, max_length=1000)
    provider_reference: str | None = Field(default=None, max_length=200)

    @model_validator(mode="after")
    def validate_goal_inputs(self) -> AgentPlanRequest:
        if self.goal == "find_places" and not self.query:
            raise ValueError("Mekân aramak için query alanı gerekli.")
        if self.goal == "plan_route" and (self.origin is None or self.destination is None):
            raise ValueError("Rota planlamak için başlangıç ve hedef koordinatları gerekli.")
        if self.goal == "report_barrier" and (
            self.barrier_type is None
            or (
                self.place_id is None
                and (self.latitude is None or self.longitude is None)
            )
        ):
            raise ValueError(
                "Engel bildirimi için mekân veya koordinat ile barrier_type gerekli."
            )
        if self.goal == "contact_provider" and not self.provider_reference:
            raise ValueError("Hizmet koordinasyonu için provider_reference gerekli.")
        return self


class AgentExecuteRequest(BaseModel):
    consent_granted: bool = False


class AgentToolOut(BaseModel):
    name: AgentToolName
    specialist: AgentSpecialist
    description: str
    available: bool
    read_only: bool
    requires_user_consent: bool
    requires_human_approval: bool


class AgentPlanActionOut(BaseModel):
    tool: AgentToolName
    specialist: AgentSpecialist
    status: PlanStatus
    summary: str
    requires_user_consent: bool
    consent_granted: bool = False
    requires_human_approval: bool
    execution_performed: Literal[False] = False


class AgentPlanOut(BaseModel):
    plan_id: uuid.UUID
    goal: AgentGoal
    planner: Literal["deterministic_v1"] = "deterministic_v1"
    model_backed: Literal[False] = False
    execution_performed: Literal[False] = False
    user_message: str
    actions: list[AgentPlanActionOut]
    safety_notice: str


class AgentExecutionOut(BaseModel):
    plan_id: uuid.UUID
    goal: AgentGoal
    tool: AgentToolName
    status: Literal["completed", "failed", "unavailable"]
    execution_performed: bool
    consent_recorded: bool
    result: dict[str, Any]
    message: str


class AgentRunHistoryOut(BaseModel):
    id: uuid.UUID
    goal: AgentGoal
    status: str
    created_at: datetime
    executed_at: datetime | None
    result: dict[str, Any] | None


class AgentMessageRequest(BaseModel):
    message: str = Field(min_length=2, max_length=2000)
    locale: Literal["tr", "en", "ar"] = "tr"
    model_consent_granted: bool = False


class AgentIntent(BaseModel):
    """LLM çıktısı: yalnızca yapılandırılmış niyet; araç adı veya onay içeremez."""

    model_config = ConfigDict(extra="forbid")

    goal: AgentGoal | None = None
    query: str | None = Field(default=None, max_length=200)
    origin: Coordinate | None = None
    destination: Coordinate | None = None
    profile_id: uuid.UUID | None = None
    place_id: uuid.UUID | None = None
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    barrier_type: Literal[
        "stairs",
        "broken_elevator",
        "broken_ramp",
        "closed_entrance",
        "construction",
        "temporary_closure",
        "other",
    ] | None = None
    description: str | None = Field(default=None, max_length=1000)
    provider_reference: str | None = Field(default=None, max_length=200)


class AgentInterpretationOut(BaseModel):
    model_backed: Literal[True] = True
    intent: AgentIntent
    needs_clarification: bool
    clarification_question: str | None = None
