from __future__ import annotations

import math
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.places import Place, PlaceEntrance
from app.models.routes import RouteRequest, RouteStep


def _haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6371000.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlmb / 2) ** 2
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


async def _place_accessible(
    session: AsyncSession, place: Place, needs: list[str]
) -> bool:
    if place.is_active is False:
        return False
    if "no_stairs" not in needs:
        return True

    from app.models.places import AccessFeature

    features = (
        await session.scalars(
            select(AccessFeature).where(
                AccessFeature.place_id == place.id,
                AccessFeature.deleted_at.is_(None),
                AccessFeature.is_active.is_(True),
                AccessFeature.feature_type.in_({"ramp", "elevator"}),
                AccessFeature.status == "accessible",
            )
        )
    ).all()
    # Unknown, pending, partially accessible, or inaccessible records are
    # never treated as proof of step-free access. Entrance-level evidence must
    # belong to an active public entrance.
    for feature in features:
        if feature.entrance_id is None:
            return True
        entrance = await session.get(PlaceEntrance, feature.entrance_id)
        if (
            entrance is not None
            and entrance.deleted_at is None
            and entrance.is_active
            and entrance.is_public
        ):
            return True
    return False


async def create_route(
    session: AsyncSession,
    user_id: uuid.UUID | None,
    *,
    origin_lat: float,
    origin_lon: float,
    dest_lat: float,
    dest_lon: float,
    needs: list[str],
    parent_route_id: uuid.UUID | None = None,
    variant: str | None = None,
    excluded_place_ids: set[uuid.UUID] | None = None,
) -> RouteRequest:
    excluded = excluded_place_ids or set()
    route = RouteRequest(
        user_id=user_id,
        origin_latitude=origin_lat,
        origin_longitude=origin_lon,
        destination_latitude=dest_lat,
        destination_longitude=dest_lon,
        profile_snapshot={"needs": needs},
        status="pending",
        parent_route_id=parent_route_id,
        variant=variant,
    )
    session.add(route)
    await session.flush()

    min_lat = min(origin_lat, dest_lat) - 0.02
    max_lat = max(origin_lat, dest_lat) + 0.02
    min_lon = min(origin_lon, dest_lon) - 0.02
    max_lon = max(origin_lon, dest_lon) + 0.02
    candidates = await list_places_in_bbox(
        session, min_lat=min_lat, max_lat=max_lat, min_lon=min_lon, max_lon=max_lon, limit=20
    )

    accessible: list[Place] = []
    for place in candidates:
        if place.id in excluded:
            continue
        if await _place_accessible(session, place, needs):
            accessible.append(place)

    accessible.sort(
        key=lambda p: _haversine(
            origin_lat, origin_lon, float(p.latitude or 0.0), float(p.longitude or 0.0)
        )
    )

    steps: list[RouteStep] = []
    order = 1
    cursor_lat, cursor_lon = origin_lat, origin_lon

    for place in accessible[:5]:
        dist = _haversine(
            cursor_lat, cursor_lon, float(place.latitude or 0.0), float(place.longitude or 0.0)
        )
        duration = int(dist / 1.2)
        entrance = (
            await session.scalars(
                select(PlaceEntrance).where(
                    PlaceEntrance.place_id == place.id, PlaceEntrance.deleted_at.is_(None)
                )
            )
        ).first()
        step = RouteStep(
            route_id=route.id,
            step_order=order,
            instruction=f"{place.name} mekânına ilerleyin",
            distance_m=round(dist, 1),
            duration_s=duration,
            place_id=place.id,
            entrance_id=entrance.id if entrance else None,
            accessibility_note=(
                "Kayıtlı basamaksız erişim özelliği var; saha doğrulaması gerekir"
                if "no_stairs" in needs
                else "Erişilebilirlik doğrulanmadı; demo rota navigasyon değildir"
            ),
        )
        steps.append(step)
        session.add(step)
        order += 1
        cursor_lat, cursor_lon = float(place.latitude or 0.0), float(place.longitude or 0.0)

    final_dist = _haversine(cursor_lat, cursor_lon, dest_lat, dest_lon)
    final_step = RouteStep(
        route_id=route.id,
        step_order=order,
        instruction="Hedefe ulaşın",
        distance_m=round(final_dist, 1),
        duration_s=int(final_dist / 1.2),
        accessibility_note=None,
    )
    steps.append(final_step)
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


async def create_route_options(
    session: AsyncSession, route: RouteRequest
) -> list[RouteRequest]:
    needs = list((route.profile_snapshot or {}).get("needs") or [])
    variants: list[tuple[str, list[str]]] = [("default", needs)]
    accessible_needs = list(set(needs) | {"no_stairs"})
    if accessible_needs != needs:
        variants.append(("accessible", accessible_needs))
    else:
        variants.append(("accessible", needs))

    results: list[RouteRequest] = []
    for label, variant_needs in variants:
        created = await create_route(
            session,
            route.user_id,
            origin_lat=route.origin_latitude,
            origin_lon=route.origin_longitude,
            dest_lat=route.destination_latitude,
            dest_lon=route.destination_longitude,
            needs=variant_needs,
            parent_route_id=route.id,
            variant=label,
        )
        results.append(created)
    return results


async def replan_route(session: AsyncSession, route: RouteRequest) -> RouteRequest:
    needs = list((route.profile_snapshot or {}).get("needs") or [])
    excluded: set[uuid.UUID] = set()
    from app.modules.barriers import service as barrier_service

    barriers = await barrier_service.list_barriers(session, status_filter="active", limit=500)
    for barrier in barriers:
        if barrier.place_id is not None:
            excluded.add(barrier.place_id)
        if barrier.entrance_id is not None:
            entrance = await session.get(PlaceEntrance, barrier.entrance_id)
            if entrance is not None and entrance.deleted_at is None:
                excluded.add(entrance.place_id)

    return await create_route(
        session,
        route.user_id,
        origin_lat=route.origin_latitude,
        origin_lon=route.origin_longitude,
        dest_lat=route.destination_latitude,
        dest_lon=route.destination_longitude,
        needs=needs,
        parent_route_id=route.id,
        variant="replan",
        excluded_place_ids=excluded,
    )
