import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.modules.auth.deps import CurrentUser
from app.modules.places.schemas import PlaceOut
from app.modules.routes import service
from app.modules.routes.schemas import RouteCreateIn, RouteFeedbackIn, RouteOut

router = APIRouter(tags=["routes"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]


@router.get("/map/places", response_model=list[PlaceOut])
async def map_places(
    session: SessionDep,
    min_lat: float = Query(..., ge=-90, le=90),
    max_lat: float = Query(..., ge=-90, le=90),
    min_lon: float = Query(..., ge=-180, le=180),
    max_lon: float = Query(..., ge=-180, le=180),
    limit: int = Query(default=100, ge=1, le=500),
) -> list[PlaceOut]:
    if min_lat > max_lat or min_lon > max_lon:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Geçersiz koordinat kutusu."
        )
    items = await service.list_places_in_bbox(
        session,
        min_lat=min_lat,
        max_lat=max_lat,
        min_lon=min_lon,
        max_lon=max_lon,
        limit=limit,
    )
    return [PlaceOut.model_validate(item) for item in items]


@router.post("/routes", response_model=RouteOut, status_code=status.HTTP_201_CREATED)
async def create_route(
    payload: RouteCreateIn, user: CurrentUser, session: SessionDep
) -> RouteOut:
    try:
        route = await service.create_route(
            session,
            user.id,
            origin_lat=payload.origin_latitude,
            origin_lon=payload.origin_longitude,
            dest_lat=payload.destination_latitude,
            dest_lon=payload.destination_longitude,
            needs=payload.needs,
        )
    except service.RouteProviderError as error:
        raise HTTPException(status_code=error.status_code, detail=error.message) from error
    return RouteOut.model_validate(route)


@router.get("/routes", response_model=list[RouteOut])
async def list_routes(user: CurrentUser, session: SessionDep) -> list[RouteOut]:
    items = await service.list_user_routes(session, user.id)
    return [RouteOut.model_validate(item) for item in items]


@router.get("/routes/{route_id}", response_model=RouteOut)
async def get_route(route_id: str, user: CurrentUser, session: SessionDep) -> RouteOut:
    try:
        parsed = uuid.UUID(route_id)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Rota bulunamadı."
        ) from error
    route = await service.get_route(session, parsed, user.id)
    if route is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rota bulunamadı.")
    return RouteOut.model_validate(route)


@router.post("/routes/{route_id}/feedback", status_code=status.HTTP_204_NO_CONTENT)
async def route_feedback(
    route_id: str, payload: RouteFeedbackIn, user: CurrentUser, session: SessionDep
) -> None:
    try:
        parsed = uuid.UUID(route_id)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Rota bulunamadı."
        ) from error
    route = await service.get_route(session, parsed, user.id)
    if route is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rota bulunamadı.")
    # Geri bildirim audit log'a yazılır (DEMO: e-posta/bildirim yok).
    from app.models import AuditLog

    session.add(
        AuditLog(
            actor_id=user.id,
            action="route.feedback",
            target_type="route",
            target_id=str(route.id),
            meta={"rating": payload.rating, "comment": payload.comment},
        )
    )
    await session.commit()
    return None


@router.post("/routes/{route_id}/options", response_model=list[RouteOut])
async def route_options(route_id: str, user: CurrentUser, session: SessionDep) -> list[RouteOut]:
    try:
        parsed = uuid.UUID(route_id)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Rota bulunamadı."
        ) from error
    route = await service.get_route(session, parsed, user.id)
    if route is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rota bulunamadı.")
    try:
        items = await service.create_route_options(session, route)
    except service.RouteProviderError as error:
        raise HTTPException(status_code=error.status_code, detail=error.message) from error
    return [RouteOut.model_validate(item) for item in items]


@router.post(
    "/routes/{route_id}/replan",
    response_model=RouteOut,
    status_code=status.HTTP_201_CREATED,
)
async def replan_route(route_id: str, user: CurrentUser, session: SessionDep) -> RouteOut:
    try:
        parsed = uuid.UUID(route_id)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Rota bulunamadı."
        ) from error
    route = await service.get_route(session, parsed, user.id)
    if route is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rota bulunamadı.")
    try:
        created = await service.replan_route(session, route)
    except service.RouteProviderError as error:
        raise HTTPException(status_code=error.status_code, detail=error.message) from error
    return RouteOut.model_validate(created)
