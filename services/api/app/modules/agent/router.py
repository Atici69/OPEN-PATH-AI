"""OPEN PATH AI ajan planlama ve kontrollü araç yürütme uçları."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.models import AuditLog
from app.modules.agent import llm, service
from app.modules.agent.schemas import (
    AgentExecuteRequest,
    AgentInterpretationOut,
    AgentMessageRequest,
    AgentExecutionOut,
    AgentPlanOut,
    AgentPlanRequest,
    AgentRunHistoryOut,
    AgentToolOut,
)
from app.modules.auth.deps import CurrentUser

router = APIRouter(prefix="/agent", tags=["agent"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]


def _to_http(error: service.AgentError) -> HTTPException:
    return HTTPException(status_code=error.status_code, detail=error.message)


@router.get("/tools", response_model=list[AgentToolOut])
async def read_tool_catalog(user: CurrentUser) -> list[AgentToolOut]:
    return service.tool_catalog()



@router.post("/interpret", response_model=AgentInterpretationOut)
async def interpret_task(
    payload: AgentMessageRequest, user: CurrentUser, session: SessionDep
) -> AgentInterpretationOut:
    if not payload.model_consent_granted:
        raise HTTPException(
            status_code=403,
            detail=(\n                "Mesajınızın harici yapay zekâ sağlayıcısına gönderilmesi için açık onay gerekli."\n            ),
        )
    try:
        interpretation = await llm.interpret_message(payload.message, payload.locale)
    except llm.AgentModelError as error:
        raise HTTPException(status_code=error.status_code, detail=error.message) from error
    session.add(
        AuditLog(
            actor_id=user.id,
            action="agent.intent_interpreted",
            target_type="agent_intent",
            target_id=None,
            meta={"locale": payload.locale, "model_backed": True},
        )
    )
    await session.commit()
    return interpretation


@router.post("/plan", response_model=AgentPlanOut, status_code=201)
async def plan_task(
    payload: AgentPlanRequest, user: CurrentUser, session: SessionDep
) -> AgentPlanOut:
    return await service.create_plan(session, user, payload)


@router.get("/runs", response_model=list[AgentRunHistoryOut])
async def read_agent_runs(
    user: CurrentUser,
    session: SessionDep,
    limit: int = Query(default=50, ge=1, le=100),
) -> list[AgentRunHistoryOut]:
    return await service.list_runs(session, user, limit)


@router.post("/runs/{plan_id}/execute", response_model=AgentExecutionOut)
async def execute_agent_plan(
    plan_id: uuid.UUID,
    payload: AgentExecuteRequest,
    user: CurrentUser,
    session: SessionDep,
) -> AgentExecutionOut:
    try:
        return await service.execute_plan(
            session,
            user,
            plan_id,
            consent_granted=payload.consent_granted,
        )
    except service.AgentError as error:
        raise _to_http(error) from error
