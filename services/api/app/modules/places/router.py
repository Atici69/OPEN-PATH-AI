import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.modules.auth.deps import CurrentUser
from app.modules.places import service
from app.modules.places.schemas import PlaceIn, PlaceListOut, PlaceOut, PlaceUpdate

router = APIRouter(prefix="/places", tags=["places"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]


def _to_http(error: service.PlaceError) -> HTTPException:
    return HTTPException(status_code=error.status_code, detail=error.message)


@router.get("", response_model=PlaceListOut)
async def list_places(
    session: SessionDep,
    city: str | None = Query(default=None, max_length=120),
    category: str | None = Query(default=None, max_length=64),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> PlaceListOut:
    items, total = await service.list_places(
        session, city=city, category=category, limit=limit, offset=offset
    )
    return PlaceListOut(items=[PlaceOut.model_validate(item) for item in items], total=total)


@router.get("/{place_id}", response_model=PlaceOut)
async def get_place(place_id: str, session: SessionDep) -> PlaceOut:
    try:
        parsed = uuid.UUID(place_id)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Mekân bulunamadı."
        ) from error
    place = await service.get_place(session, parsed)
    if place is None or place.deleted_at is not None or not place.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mekân bulunamadı.")
    return PlaceOut.model_validate(place)


@router.post("", response_model=PlaceOut, status_code=status.HTTP_201_CREATED)
async def create_place(payload: PlaceIn, user: CurrentUser, session: SessionDep) -> PlaceOut:
    try:
        place = await service.create_place(session, user, payload)
    except service.PlaceError as error:
        raise _to_http(error) from error
    return PlaceOut.model_validate(place)


@router.patch("/{place_id}", response_model=PlaceOut)
async def update_place(
    place_id: str, payload: PlaceUpdate, user: CurrentUser, session: SessionDep
) -> PlaceOut:
    try:
        parsed = uuid.UUID(place_id)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Mekân bulunamadı."
        ) from error
    place = await service.get_place(session, parsed)
    if place is None or place.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mekân bulunamadı.")
    try:
        updated = await service.update_place(session, user, place, payload)
    except service.PlaceError as error:
        raise _to_http(error) from error
    return PlaceOut.model_validate(updated)
