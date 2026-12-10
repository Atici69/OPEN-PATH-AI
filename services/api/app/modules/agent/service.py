"""Ajan planlama, kullanıcı onaylı araç yürütme ve denetim izi."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AccessProfile, AuditLog, User
from app.models.agent import AgentRun
from app.models.places import Place
from app.modules.agent.registry import get_tool, list_tools
from app.modules.agent.schemas import (
    AgentExecutionOut,
    AgentGoal,
    AgentPlanActionOut,
    AgentPlanOut,
    AgentPlanRequest,
    AgentRunHistoryOut,
    AgentToolName,
    AgentToolOut,
    PlanStatus,
)
from app.modules.barriers import service as barrier_service
from app.modules.barriers.schemas import BarrierCreateIn
from app.modules.routes import service as route_service
from app.modules.routes.schemas import SUPPORTED_ROUTE_NEEDS


class AgentError(Exception):
    """Ajan planı veya araç yürütme hatası."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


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


def _goal_tool(goal: AgentGoal) -> AgentToolName:
    mapping: dict[AgentGoal, AgentToolName] = {
        "find_places": "places.search",
        "plan_route": "routes.plan",
        "report_barrier": "barriers.report",
        "contact_provider": "providers.contact",
    }
    return mapping[goal]


def _status(
    *,
    available: bool,
    requires_consent: bool,
    requires_human_approval: bool,
) -> PlanStatus:
    if not available:
        return "unavailable"
    if requires_consent:
        return "awaiting_consent"
    if requires_human_approval:
        return "awaiting_human_approval"
    return "proposed"


def _build_plan(plan_id: uuid.UUID, payload: AgentPlanRequest) -> AgentPlanOut:
    tool = get_tool(_goal_tool(payload.goal))
    plan_status = _status(
        available=tool.available,
        requires_consent=tool.requires_user_consent,
        requires_human_approval=tool.requires_human_approval,
    )
    summaries = {
        "find_places": f"'{payload.query}' araması için kayıtlı mekân verileri incelenecek.",
        "plan_route": "Başlangıç ve hedef koordinatları için rota önerisi hazırlanacak.",
        "report_barrier": "Belirtilen mekândaki erişim engeli bildirimi hazırlanacak.",
        "contact_provider": "Hizmet sağlayıcıyla iletişim talebi hazırlanacak.",
    }
    messages = {
        "tr": "Plan hazırlandı; yürütme için gereken kullanıcı onayı ayrıca alınacak.",
        "en": "The plan is ready; required user consent will be requested separately.",
        "ar": "الخطة جاهزة؛ ستتم مطالبة المستخدم بالموافقة بشكل منفصل.",
    }
    return AgentPlanOut(
        plan_id=plan_id,
        goal=payload.goal,
        user_message=messages[payload.locale],
        actions=[
            AgentPlanActionOut(
                tool=tool.name,
                specialist=tool.specialist,
                status=plan_status,
                summary=summaries[payload.goal],
                requires_user_consent=tool.requires_user_consent,
                requires_human_approval=tool.requires_human_approval,
            )
        ],
        safety_notice=(
            "Planlama çekirdeği deterministiktir; LLM kullanılmaz. "
            "Plan tek başına işlem yapmaz. Yazma işlemleri yürütülmeden önce ayrı kullanıcı "
            "onayı gerekir. Hizmet sağlayıcı iletişimi henüz etkin değildir. "
            "Erişilebilirlik bilgisi doğrulanmamışsa doğrulanmış gibi sunulamaz."
        ),
    )


async def create_plan(
    session: AsyncSession, user: User, payload: AgentPlanRequest
) -> AgentPlanOut:
    run_id = uuid.uuid4()
    plan = _build_plan(run_id, payload)
    run = AgentRun(
        id=run_id,
        user_id=user.id,
        goal=payload.goal,
        status="planned",
        request_payload=payload.model_dump(mode="json"),
        plan_payload=plan.model_dump(mode="json"),
    )
    session.add(run)
    session.add(
        AuditLog(
            actor_id=user.id,
            action="agent.plan_created",
            target_type="agent_run",
            target_id=str(run_id),
            meta={"goal": payload.goal, "planner": "deterministic_v1"},
        )
    )
    await session.commit()
    return plan


async def list_runs(
    session: AsyncSession, user: User, limit: int = 50
) -> list[AgentRunHistoryOut]:
    runs = (
        await session.scalars(
            select(AgentRun)
            .where(AgentRun.user_id == user.id)
            .order_by(AgentRun.created_at.desc())
            .limit(limit)
        )
    ).all()
    return [
        AgentRunHistoryOut(
            id=run.id,
            goal=run.goal,  # type: ignore[arg-type]
            status=run.status,
            created_at=run.created_at,
            executed_at=run.executed_at,
            result=run.result_payload,
        )
        for run in runs
    ]


async def _execute_find_places(
    session: AsyncSession, payload: AgentPlanRequest
) -> dict[str, Any]:
    query = payload.query or ""
    pattern = f"%{query}%"
    places = (
        await session.scalars(
            select(Place)
            .where(
                Place.is_active.is_(True),
                Place.deleted_at.is_(None),
                or_(
                    Place.name.ilike(pattern),
                    Place.description.ilike(pattern),
                    Place.category.ilike(pattern),
                    Place.address.ilike(pattern),
                    Place.city.ilike(pattern),
                ),
            )
            .order_by(Place.created_at.desc())
            .limit(20)
        )
    ).all()
    return {
        "items": [
            {
                "id": str(place.id),
                "name": place.name,
                "category": place.category,
                "address": place.address,
                "city": place.city,
                "latitude": place.latitude,
                "longitude": place.longitude,
                "accessibility_notice": "Erişilebilirlik durumu ayrıca doğrulanmalıdır.",
            }
            for place in places
        ],
        "total": len(places),
    }


async def _execute_plan_route(
    session: AsyncSession, user: User, payload: AgentPlanRequest
) -> dict[str, Any]:
    profile: AccessProfile | None = None
    if payload.profile_id is not None:
        profile = await session.scalar(
            select(AccessProfile).where(
                AccessProfile.id == payload.profile_id,
                AccessProfile.user_id == user.id,
                AccessProfile.deleted_at.is_(None),
            )
        )
        if profile is None:
            raise AgentError("Seçilen erişilebilirlik profili bulunamadı.", 404)
    else:
        profiles = (
            await session.scalars(
                select(AccessProfile).where(
                    AccessProfile.user_id == user.id,
                    AccessProfile.deleted_at.is_(None),
                )
            )
        ).all()
        if len(profiles) > 1:
            raise AgentError(
                "Birden fazla erişilebilirlik profiliniz var; rota planı için profil seçin.",
                422,
            )
        if profiles:
            profile = profiles[0]

    needs = list(profile.needs) if profile is not None else []
    unsupported = sorted(set(needs) - SUPPORTED_ROUTE_NEEDS)
    if unsupported:
        raise AgentError(
            "Rota motoru profilinizdeki şu ihtiyaçları henüz uygulamıyor: "
            + ", ".join(unsupported),
            422,
        )
    if payload.origin is None or payload.destination is None:
        raise AgentError("Başlangıç ve hedef koordinatları gerekli.", 422)

    route = await route_service.create_route(
        session,
        user.id,
        origin_lat=payload.origin.latitude,
        origin_lon=payload.origin.longitude,
        dest_lat=payload.destination.latitude,
        dest_lon=payload.destination.longitude,
        needs=needs,
    )
    return {
        "route_id": str(route.id),
        "status": route.status,
        "provider": (route.profile_snapshot or {}).get("provider", "demo"),
        "accessibility_status": (route.profile_snapshot or {}).get(
            "accessibility_status", "not_verified"
        ),
        "steps": [
            {
                "order": step.step_order,
                "instruction": step.instruction,
                "distance_m": step.distance_m,
                "duration_s": step.duration_s,
                "accessibility_note": step.accessibility_note,
            }
            for step in route.steps
        ],
        "notice": (
            "Demo rota navigasyon değildir; Valhalla yaya rotası da basamaksız geçiş "
            "veya saha erişilebilirliği garantisi vermez."
        ),
    }


async def _execute_report_barrier(
    session: AsyncSession, user: User, payload: AgentPlanRequest
) -> dict[str, Any]:
    if payload.barrier_type is None or (
        payload.place_id is None and (payload.latitude is None or payload.longitude is None)
    ):
        raise AgentError("Mekân veya koordinat ile engel türü gerekli.", 422)
    try:
        barrier = await barrier_service.create_barrier(
            session,
            user,
            BarrierCreateIn(
                place_id=payload.place_id,
                latitude=payload.latitude,
                longitude=payload.longitude,
                barrier_type=payload.barrier_type,
                description=payload.description,
            ),
        )
    except barrier_service.BarrierError as error:
        raise AgentError(error.message, error.status_code) from error
    return {
        "barrier_id": str(barrier.id),
        "place_id": str(barrier.place_id) if barrier.place_id else None,
        "barrier_type": barrier.barrier_type,
        "status": barrier.status,
        "notice": "Bildirim kaydedildi; doğrulama ve çözüm süreci ayrıca yürütülür.",
    }


async def execute_plan(
    session: AsyncSession,
    user: User,
    plan_id: uuid.UUID,
    *,
    consent_granted: bool,
) -> AgentExecutionOut:
    run = await session.scalar(
        select(AgentRun).where(AgentRun.id == plan_id, AgentRun.user_id == user.id)
    )
    if run is None:
        raise AgentError("Ajan planı bulunamadı.", 404)
    if run.status != "planned":
        raise AgentError("Bu plan daha önce yürütülmüş veya yürütülmekte.", 409)

    payload = AgentPlanRequest.model_validate(run.request_payload)
    tool = get_tool(_goal_tool(payload.goal))
    if not tool.available:
        await session.execute(
            update(AgentRun)
            .where(AgentRun.id == plan_id, AgentRun.status == "planned")
            .values(status="unavailable", executed_at=datetime.now(UTC))
        )
        await session.commit()
        return AgentExecutionOut(
            plan_id=plan_id,
            goal=payload.goal,
            tool=tool.name,
            status="unavailable",
            execution_performed=False,
            consent_recorded=False,
            result={"reason": "Bu araç henüz etkinleştirilmedi."},
            message="Hizmet sağlayıcı koordinasyonu henüz kullanılamıyor.",
        )
    if tool.requires_user_consent and not consent_granted:
        raise AgentError("Bu işlem için açık kullanıcı onayı gerekli.", 403)

    claim = await session.execute(
        update(AgentRun)
        .where(
            AgentRun.id == plan_id,
            AgentRun.user_id == user.id,
            AgentRun.status == "planned",
        )
        .values(
            status="running",
            consent_granted_at=datetime.now(UTC)
            if tool.requires_user_consent and consent_granted
            else None,
        )
    )
    if claim.rowcount != 1:
        await session.rollback()
        raise AgentError("Plan başka bir istek tarafından yürütülüyor veya tamamlandı.", 409)
    await session.commit()

    try:
        if payload.goal == "find_places":
            result = await _execute_find_places(session, payload)
        elif payload.goal == "plan_route":
            result = await _execute_plan_route(session, user, payload)
        elif payload.goal == "report_barrier":
            result = await _execute_report_barrier(session, user, payload)
        else:
            raise AgentError("Bu araç henüz etkinleştirilmedi.", 501)
    except AgentError as error:
        await session.rollback()
        await session.execute(
            update(AgentRun)
            .where(AgentRun.id == plan_id)
            .values(
                status="failed",
                error_code=f"agent_{error.status_code}",
                executed_at=datetime.now(UTC),
            )
        )
        session.add(
            AuditLog(
                actor_id=user.id,
                action="agent.execution_failed",
                target_type="agent_run",
                target_id=str(plan_id),
                meta={"tool": tool.name, "status_code": error.status_code},
            )
        )
        await session.commit()
        raise
    except (route_service.RouteProviderError, ValueError) as error:
        await session.rollback()
        await session.execute(
            update(AgentRun)
            .where(AgentRun.id == plan_id)
            .values(
                status="failed",
                error_code="agent_provider_error",
                executed_at=datetime.now(UTC),
            )
        )
        session.add(
            AuditLog(
                actor_id=user.id,
                action="agent.execution_failed",
                target_type="agent_run",
                target_id=str(plan_id),
                meta={"tool": tool.name, "error_type": type(error).__name__},
            )
        )
        await session.commit()
        raise AgentError("İstenen işlem güvenli biçimde tamamlanamadı.", 422) from error
    except Exception as error:
        await session.rollback()
        await session.execute(
            update(AgentRun)
            .where(AgentRun.id == plan_id)
            .values(
                status="failed",
                error_code="agent_internal_error",
                executed_at=datetime.now(UTC),
            )
        )
        session.add(
            AuditLog(
                actor_id=user.id,
                action="agent.execution_failed",
                target_type="agent_run",
                target_id=str(plan_id),
                meta={"tool": tool.name, "error_type": type(error).__name__},
            )
        )
        await session.commit()
        raise AgentError("Ajan aracı yürütülürken beklenmeyen bir hata oluştu.", 500) from error

    await session.execute(
        update(AgentRun)
        .where(AgentRun.id == plan_id)
        .values(
            status="completed",
            result_payload=result,
            executed_at=datetime.now(UTC),
            error_code=None,
        )
    )
    session.add(
        AuditLog(
            actor_id=user.id,
            action="agent.execution_completed",
            target_type="agent_run",
            target_id=str(plan_id),
            meta={"tool": tool.name, "consent_recorded": tool.requires_user_consent},
        )
    )
    await session.commit()
    return AgentExecutionOut(
        plan_id=plan_id,
        goal=payload.goal,
        tool=tool.name,
        status="completed",
        execution_performed=True,
        consent_recorded=tool.requires_user_consent,
        result=result,
        message="İşlem tamamlandı.",
    )
