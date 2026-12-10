"""OPEN PATH AI ajan planlama uçları."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.modules.agent import service
from app.modules.agent.schemas import AgentPlanOut, AgentPlanRequest, AgentToolOut
from app.modules.auth.deps import CurrentUser

router = APIRouter(prefix="/agent", tags=["agent"])


@router.get("/tools", response_model=list[AgentToolOut])
async def read_tool_catalog(user: CurrentUser) -> list[AgentToolOut]:
    return service.tool_catalog()


@router.post("/plan", response_model=AgentPlanOut)
async def plan_task(payload: AgentPlanRequest, user: CurrentUser) -> AgentPlanOut:
    return service.create_plan(payload)
