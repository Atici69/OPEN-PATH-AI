from __future__ import annotations

import math
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.places import AccessFeature, Place, PlaceEntrance
from app.models.routes import RouteRequest, RouteStep

# Only needs backed by a positively recorded access feature are applied by this
# prototype. Unsupported profile needs are rejected by the request schema.
FEATURE_REQUIREMENTS: dict[str, tuple[frozenset[str], ...]] = {
    "no_stairs": (frozenset({"ramp", "elevator"}),),
    "ramp": (frozenset({"ramp"}),),
    "elevator": (frozenset({"elevator"}),),
    "accessible_toilet": (frozenset({"toilet"}),),
    "hearing_support": (frozenset({"hearing_support"}),),
}


def _haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6371000.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlmb / 2) ** 2
    a = min(1.0, max(0.0, a))
    return 2 * radius * math.asin(math.sqrt(a))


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


async def _select_route_entrance(
    session: AsyncSession, place: Place, needs: list[str]
) -> PlaceEntrance | None:
    entrances = (
        await session.scalars(
            select(PlaceEntrance)
            .where(
                PlaceEntrance.place_id == place.id,
                PlaceEntrance.deleted_at.is_(None),
                PlaceEntrance.is_active.is_(True),
                PlaceEntrance.is_public.is_(True),
            )
            .order_by(PlaceEntrance.created_at.asc())
        )
    ).all()

    if not needs:
        return entrances[0] if entrances else None

    requirements = [
        required
        for need in needs
        if (required := FEATURE_REQUIREMENTS.get(need)) is not None
    ]
    if len(requirements) != len(needs):
        return None

    for entrance in entrances:
        features = (
            await session.scalars(
                select(AccessFeature).where(
                    AccessFeature.place_id == place.id,
                    AccessFeature.entrance_id == entrance.id,
                    AccessFeature.deleted_at.is_(None),
                    AccessFeature.is_active.is_(True),
                )
            )
        ).all()
        confirmed_types = {
            feature.feature_type for feature in features if feature.status == "accessible"
        }
        if all(
            any(bool(option & confirmed_types) for option in options)
            for options in requirements
        ):
            return entrance

    return None


async def create_route(
    session: AsyncSession,
    user_id: uuid.UUID | None,
    *,
    origin_lat: float,
    origin_lon: float,
    dest_lat: float,
    dest_lon: float,
    needs: list[str],
) -> RouteRequest:
    route = RouteRequest(
        user_id=user_id,
        origin_latitude=origin_lat,
        origin_longitude=origin_lon,
        destination_latitude=dest_lat,
        destination_longitude=dest_lon,
        profile_snapshot={"needs": needs},
        status="pending",
    )
    session.add(route)
    await session.flush()

    min_lat = min(origin_lat, dest_lat) - 0.02
    max_lat = max(origin_lat, dest_lat) + 0.02
    min_lon = min(origin_lon, dest_lon) - 0.02
    max_lon = max(origin_lon, dest_lon) + 0.02
    candidates = await list_places_in_bbox(
        session,
        min_lat=min_lat,
        max_lat=max_lat,
        min_lon=min_lon,
        max_lon=max_lon,
        limit=20,
    )

    accessible: list[tuple[Place, PlaceEntrance | None]] = []
    for place in candidates:
        entrance = await _select_route_entrance(session, place, needs)
        if not needs or entrance is not None:
            accessible.append((place, entrance))

    accessible.sort(
        key=lambda item: _haversine(
            origin_lat,
            origin_lon,
            float(item[0].latitude or 0.0),
            float(item[0].longitude or 0.0),
        )
    )

    order = 1
    cursor_lat, cursor_lon = origin_lat, origin_lon

    for place, entrance in accessible[:5]:
        place_lat = float(place.latitude) if place.latitude is not None else cursor_lat
        place_lon = float(place.longitude) if place.longitude is not None else cursor_lon
        dist = _haversine(cursor_lat, cursor_lon, place_lat, place_lon)
        duration = int(dist / 1.2)
        step = RouteStep(
            route_id=route.id,
            step_order=order,
            instruction=f"{place.name} mekânına ilerleyin",
            distance_m=round(dist, 1),
            duration_s=duration,
            place_id=place.id,
            entrance_id=entrance.id if entrance else None,
            accessibility_note=(
                "Seçilen girişte ihtiyaçla eşleşen erişim özelliği kayıtlı"
                if needs
                else "Erişilebilirlik durumu ayrıca doğrulanmalıdır"
            ),
        )
        session.add(step)
        order += 1
        cursor_lat, cursor_lon = place_lat, place_lon

    final_dist = _haversine(cursor_lat, cursor_lon, dest_lat, dest_lon)
    final_step = RouteStep(
        route_id=route.id,
        step_order=order,
        instruction="Hedefe ulaşın",
        distance_m=round(final_dist, 1),
        duration_s=int(final_dist / 1.2),
        accessibility_note=None,
    )
    session.add(final_step)

    route.status = "ready"
    await session.commit()
    await session.refresh(route)
    await session.refresh(route, attribute_names=["steps"])
    return route


async def get_route(
    session: AsyncSession, route_id: uuid.UUID, user_id: uuid.UUID | None
) -> RouteRequest | None:
    stmt = (
        select(RouteRequest)
        .where(RouteRequest.id == route_id)
        .options(selectinload(RouteRequest.steps))
    )
    route = (await session.scalars(stmt)).first()
    if route is None or route.deleted_at is not None:
        return None
    if route.user_id is not None and route.user_id != user_id:
        return None
    return route


async def list_user_routes(session: AsyncSession, user_id: uuid.UUID) -> list[RouteRequest]:
    rows = (
        await session.scalars(
            select(RouteRequest)
            .options(selectinload(RouteRequest.steps))
            .where(RouteRequest.user_id == user_id, RouteRequest.deleted_at.is_(None))
            .order_by(RouteRequest.created_at.desc())
        )
    ).all()
    return list(rows)
