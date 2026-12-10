from __future__ import annotations

# ruff: noqa: I001

import math
import uuid
from typing import Any

import httpx

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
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


class RouteProviderError(Exception):
    """A configured routing provider failed or cannot satisfy the requested constraint."""

    def __init__(self, message: str, status_code: int = 503) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _decode_polyline6(encoded: str) -> list[list[float]]:
    """Decode Valhalla's precision-6 encoded polyline into [latitude, longitude] pairs."""
    coordinates: list[list[float]] = []
    index = 0
    latitude = 0
    longitude = 0

    def read_delta() -> int:
        nonlocal index
        result = 0
        shift = 0
        while True:
            if index >= len(encoded):
                raise ValueError("Valhalla geometry is truncated.")
            value = ord(encoded[index]) - 63
            index += 1
            if value < 0 or value > 63:
                raise ValueError("Valhalla geometry contains an invalid character.")
            result |= (value & 0x1F) << shift
            shift += 5
            if value < 0x20:
                break
            if shift > 60:
                raise ValueError("Valhalla geometry delta is too large.")
        return ~(result >> 1) if result & 1 else result >> 1

    while index < len(encoded):
        latitude += read_delta()
        longitude += read_delta()
        coordinates.append([latitude / 1_000_000, longitude / 1_000_000])
    if len(coordinates) < 2:
        raise ValueError("Valhalla did not return a usable route geometry.")
    return coordinates


async def _fetch_valhalla_route(
    origin_lat: float, origin_lon: float, dest_lat: float, dest_lon: float
) -> dict[str, Any]:
    if not settings.valhalla_base_url:
        raise RouteProviderError("Valhalla adresi yapılandırılmamış.")
    url = f"{settings.valhalla_base_url.rstrip('/')}/route"
    payload = {
        "locations": [
            {"lat": origin_lat, "lon": origin_lon},
            {"lat": dest_lat, "lon": dest_lon},
        ],
        "costing": "pedestrian",
        "units": "kilometers",
        "directions_options": {"units": "kilometers"},
    }
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(12.0, connect=4.0)) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()
            result = response.json()
    except (httpx.HTTPError, ValueError) as error:
        raise RouteProviderError("Gerçek rota sağlayıcısına şu anda ulaşılamıyor.") from error
    if not isinstance(result, dict) or not isinstance(result.get("trip"), dict):
        raise RouteProviderError("Rota sağlayıcısı geçerli bir rota döndürmedi.", 502)
    return result


async def _create_valhalla_route(
    session: AsyncSession,
    user_id: uuid.UUID | None,
    *,
    origin_lat: float,
    origin_lon: float,
    dest_lat: float,
    dest_lon: float,
    needs: list[str],
    parent_route_id: uuid.UUID | None,
    variant: str | None,
) -> RouteRequest:
    if "no_stairs" in needs:
        raise RouteProviderError(
            "Valhalla yaya rotası basamaksız erişimi doğrulamaz; bu ihtiyaç için rota üretilemez.",
            422,
        )
    result = await _fetch_valhalla_route(origin_lat, origin_lon, dest_lat, dest_lon)
    trip = result["trip"]
    legs = trip.get("legs")
    if not isinstance(legs, list) or not legs:
        raise RouteProviderError("Rota sağlayıcısı boş güzergâh döndürdü.", 502)

    geometry: list[list[float]] = []
    parsed_steps: list[tuple[str, float, int]] = []
    for leg in legs:
        if not isinstance(leg, dict):
            raise RouteProviderError("Rota sağlayıcısı geçersiz adım döndürdü.", 502)
        shape = leg.get("shape")
        if not isinstance(shape, str):
            raise RouteProviderError("Rota geometrisi eksik.", 502)
        try:
            leg_geometry = _decode_polyline6(shape)
        except ValueError as error:
            raise RouteProviderError("Rota geometrisi okunamadı.", 502) from error
        geometry.extend(leg_geometry if not geometry else leg_geometry[1:])

        maneuvers = leg.get("maneuvers", [])
        if not isinstance(maneuvers, list):
            raise RouteProviderError("Rota adımları geçersiz.", 502)
        for maneuver in maneuvers:
            if not isinstance(maneuver, dict):
                continue
            instruction = maneuver.get("instruction")
            if not isinstance(instruction, str) or not instruction.strip():
                continue
            length_km = maneuver.get("length", 0)
            duration = maneuver.get("time", 0)
            try:
                distance_m = max(0.0, float(length_km) * 1000)
                duration_s = max(0, int(float(duration)))
            except (TypeError, ValueError) as error:
                raise RouteProviderError(
                    "Rota adımlarındaki mesafe bilgisi geçersiz.", 502
                ) from error
            parsed_steps.append((instruction[:500], distance_m, duration_s))

    if len(geometry) < 2:
        raise RouteProviderError("Rota sağlayıcısı kullanılabilir geometri döndürmedi.", 502)
    if not parsed_steps:
        summary = legs[0].get("summary", {})
        try:
            distance_m = max(0.0, float(summary.get("length", 0)) * 1000)
            duration_s = max(0, int(float(summary.get("time", 0))))
        except (AttributeError, TypeError, ValueError) as error:
            raise RouteProviderError("Rota özeti geçersiz.", 502) from error
        parsed_steps.append(("Yaya güzergâhını takip edin.", distance_m, duration_s))

    route = RouteRequest(
        user_id=user_id,
        origin_latitude=origin_lat,
        origin_longitude=origin_lon,
        destination_latitude=dest_lat,
        destination_longitude=dest_lon,
        profile_snapshot={
            "needs": needs,
            "provider": "valhalla",
            "accessibility_status": "not_verified",
            "notice": "Yaya yol ağı rotasıdır; erişilebilirlik saha verisiyle doğrulanmamıştır.",
        },
        geometry=geometry,
        status="pending",
        parent_route_id=parent_route_id,
        variant=variant,
    )
    session.add(route)
    await session.flush()
    for order, (instruction, distance_m, duration_s) in enumerate(parsed_steps, start=1):
        session.add(
            RouteStep(
                route_id=route.id,
                step_order=order,
                instruction=instruction,
                distance_m=round(distance_m, 1),
                duration_s=duration_s,
                accessibility_note="Yaya rotası; kaldırım, rampa ve basamak durumu doğrulanmadı.",
            )
        )
    route.status = "ready"
    await session.commit()
    await session.refresh(route)
    await session.refresh(route, attribute_names=["steps"])
    return route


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
    if settings.valhalla_base_url:
        return await _create_valhalla_route(
            session,
            user_id,
            origin_lat=origin_lat,
            origin_lon=origin_lon,
            dest_lat=dest_lat,
            dest_lon=dest_lon,
            needs=needs,
            parent_route_id=parent_route_id,
            variant=variant,
        )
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
    if (route.profile_snapshot or {}).get("provider") == "valhalla":
        variants: list[tuple[str, list[str]]] = [("default", needs)]
    else:
        variants = [("default", needs)]
    step_free_needs = list(dict.fromkeys([*needs, "no_stairs"]))
    if step_free_needs != needs:
        variants.append(("step_free", step_free_needs))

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
    if (route.profile_snapshot or {}).get("provider") == "valhalla":
        raise RouteProviderError(
            "Engel verisini gerçek yol ağına uygulayan yeniden planlama henüz yapılandırılmadı.",
            422,
        )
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
