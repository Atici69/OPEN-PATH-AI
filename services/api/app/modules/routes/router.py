from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.modules.auth.deps import CurrentUser
from app.modules.routes import service
from app.modules.routes.schemas import (
    FeedbackIn,
    RouteCreate,
    RouteListOut,
    RouteOptionsOut,
    RouteOut,
    RouteReplanIn,
)

router = APIRouter(prefix="/routes", tags=["routes"])

SessionDep = Depends(get_session)


def _session(dep=SessionDep) -> AsyncSession:  # type: ignore[no-untyped-def]
    return dep


@router.post("", response_model=RouteOut, status_code=status.HTTP_201_CREATED)
async def create_route(
    payload: RouteCreate,
    user: CurrentUser,
    session: AsyncSession = SessionDep,
) -> RouteOut:
    try:
        route = await service.create_route(session, user, payload)
    except service.RouteError as error:
        raise HTTPException(status_code=error.status_code, detail=error.message) from error
    return RouteOut.model_validate(route)


@router.get("", response_model=RouteListOut)
async def list_routes(user: CurrentUser, session: AsyncSession = SessionDep) -> RouteListOut:
    items = await service.list_routes(session, user)
    return RouteListOut(items=[RouteOut.model_validate(r) for r in items])


@router.get("/{route_id}", response_model=RouteOut)
async def get_route(
    route_id: str, user: CurrentUser, session: AsyncSession = SessionDep
) -> RouteOut:
    try:
        parsed = uuid.UUID(route_id)
    except ValueError as error:
        raise HTTPException(status_code=404, detail="Rota bulunamadı.") from error
    route = await service.get_route(session, user, parsed)
    if route is None:
        raise HTTPException(status_code=404, detail="Rota bulunamadı.")
    return RouteOut.model_validate(route)


@router.post("/{route_id}/feedback", status_code=status.HTTP_204_NO_CONTENT)
async def feedback(
    route_id: str,
    payload: FeedbackIn,
    user: CurrentUser,
    session: AsyncSession = SessionDep,
) -> None:
    try:
        parsed = uuid.UUID(route_id)
    except ValueError as error:
        raise HTTPException(status_code=404, detail="Rota bulunamadı.") from error
    route = await service.get_route(session, user, parsed)
    if route is None:
        raise HTTPException(status_code=404, detail="Rota bulunamadı.")
    await service.add_feedback(session, user, route, payload)


@router.post("/{route_id}/options", response_model=RouteOptionsOut)
async def options(
    route_id: str,
    user: CurrentUser,
    session: AsyncSession = SessionDep,
) -> RouteOptionsOut:
    try:
        parsed = uuid.UUID(route_id)
    except ValueError as error:
        raise HTTPException(status_code=404, detail="Rota bulunamadı.") from error
    route = await service.get_route(session, user, parsed)
    if route is None:
        raise HTTPException(status_code=404, detail="Rota bulunamadı.")
    opts = await service.build_options(session, route)
    return RouteOptionsOut(options=opts)


@router.post("/{route_id}/replan", response_model=RouteOut, status_code=status.HTTP_201_CREATED)
async def replan(
    route_id: str,
    payload: RouteReplanIn,
    user: CurrentUser,
    session: AsyncSession = SessionDep,
) -> RouteOut:
    try:
        parsed = uuid.UUID(route_id)
    except ValueError as error:
        raise HTTPException(status_code=404, detail="Rota bulunamadı.") from error
    route = await service.get_route(session, user, parsed)
    if route is None:
        raise HTTPException(status_code=404, detail="Rota bulunamadı.")
    try:
        new_route = await service.replan(session, user, route, payload)
    except service.RouteError as error:
        raise HTTPException(status_code=error.status_code, detail=error.message) from error
    return RouteOut.model_validate(new_route)
