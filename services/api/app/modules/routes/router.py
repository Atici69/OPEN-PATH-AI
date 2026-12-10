from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.modules.places.schemas import PlaceOut
from app.modules.routes import service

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
