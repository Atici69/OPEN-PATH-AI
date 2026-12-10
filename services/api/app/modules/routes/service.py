from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.places import Place


async def list_places_in_bbox(
    session: AsyncSession,
    *,
    min_lat: float,
    max_lat: float,
    min_lon: float,
    max_lon: float,
    limit: int = 100,
) -> list[Place]:
    stmt = (
        select(Place)
        .where(
            Place.is_active.is_(True),
            Place.deleted_at.is_(None),
            Place.latitude.is_not(None),
            Place.longitude.is_not(None),
            Place.latitude >= min_lat,
            Place.latitude <= max_lat,
            Place.longitude >= min_lon,
            Place.longitude <= max_lon,
        )
        .order_by(Place.created_at.desc())
        .limit(limit)
    )
    rows = (await session.scalars(stmt)).all()
    return list(rows)
