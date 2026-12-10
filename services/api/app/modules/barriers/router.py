import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.modules.auth.deps import CurrentUser
from app.modules.barriers import service
from app.modules.barriers.schemas import BarrierCreateIn, BarrierOut, BarrierResolveIn

router = APIRouter(prefix="/barriers", tags=["barriers"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]


def _to_http(error: service.BarrierError) -> HTTPException:
    return HTTPException(status_code=error.status_code, detail=error.message)


@router.post("", response_model=BarrierOut, status_code=status.HTTP_201_CREATED)
async def create_barrier(
    payload: BarrierCreateIn, user: CurrentUser, session: SessionDep
) -> BarrierOut:
    try:
        barrier = await service.create_barrier(session, user, payload)
    except service.BarrierError as error:
        raise _to_http(error) from error
    return BarrierOut.model_validate(barrier)


@router.get("", response_model=list[BarrierOut])
async def list_barriers(
    session: SessionDep,
    min_lat: float | None = Query(default=None, ge=-90, le=90),
    max_lat: float | None = Query(default=None, ge=-90, le=90),
    min_lon: float | None = Query(default=None, ge=-180, le=180),
    max_lon: float | None = Query(default=None, ge=-180, le=180),
    place_id: str | None = Query(default=None),
    status_filter: str | None = Query(default="active"),
    limit: int = Query(default=100, ge=1, le=500),
) -> list[BarrierOut]:
    parsed_place = None
    if place_id is not None:
        try:
            parsed_place = uuid.UUID(place_id)
        except ValueError as error:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Geçersiz mekân kimliği."
            ) from error
    if (
        min_lat is not None
        and max_lat is not None
        and min_lat > max_lat
    ) or (
        min_lon is not None
        and max_lon is not None
        and min_lon > max_lon
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Geçersiz koordinat kutusu."
        )
    items = await service.list_barriers(
        session,
        min_lat=min_lat,
        max_lat=max_lat,
        min_lon=min_lon,
        max_lon=max_lon,
        place_id=parsed_place,
        status_filter=status_filter,
        limit=limit,
    )
    return [BarrierOut.model_validate(item) for item in items]


@router.get("/{barrier_id}", response_model=BarrierOut)
async def get_barrier(barrier_id: str, session: SessionDep) -> BarrierOut:
    try:
        parsed = uuid.UUID(barrier_id)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Engel bulunamadı."
        ) from error
    barrier = await service.get_barrier(session, parsed)
    if barrier is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Engel bulunamadı.")
    return BarrierOut.model_validate(barrier)


@router.patch("/{barrier_id}/resolve", response_model=BarrierOut)
async def resolve_barrier(
    barrier_id: str, payload: BarrierResolveIn, user: CurrentUser, session: SessionDep
) -> BarrierOut:
    try:
        parsed = uuid.UUID(barrier_id)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Engel bulunamadı."
        ) from error
    barrier = await service.get_barrier(session, parsed)
    if barrier is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Engel bulunamadı.")
    try:
        updated = await service.resolve_barrier(session, user, barrier, payload)
    except service.BarrierError as error:
        raise _to_http(error) from error
    return BarrierOut.model_validate(updated)
