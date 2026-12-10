from __future__ import annotations

import math
import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import User
from app.models.places import Place, PlaceEntrance
from app.models.routes import RouteRequest, RouteStep
from app.modules.routes.schemas import RouteCreate, RouteReplanIn


class RouteError(Exception):
    def __init__(self, message: str, status_code: int) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


async def _candidate_places(
    session: AsyncSession, avoid: set[uuid.UUID] | None = None
) -> list[Place]:
    rows = (
        await session.scalars(
            select(Place).where(Place.is_active.is_(True), Place.deleted_at.is_(None))
        )
    ).all()
    out = []
    for p in rows:
        if p.latitude is None or p.longitude is None:
            continue
        if avoid and p.id in avoid:
            continue
        out.append(p)
    return out


async def _active_barriers(
    session: AsyncSession, now: datetime
) -> list:
    from app.models.barriers import BarrierReport

    rows = (
        await session.scalars(
            select(BarrierReport).where(BarrierReport.status == "active")
        )
    ).all()
    out = []
    for b in rows:
        if b.expected_resolution_at is not None:
            er = b.expected_resolution_at
            if er.tzinfo is None:
                er = er.replace(tzinfo=UTC)
            if er <= now:
                continue
        out.append(b)
    return out


async def _build_steps(
    session: AsyncSession,
    route: RouteRequest,
    avoid_places: set[uuid.UUID] | None = None,
    no_stairs: bool = False,
    prefer_ramp: bool = False,
) -> list[RouteStep]:
    avoid = avoid_places or set()
    places = await _candidate_places(session, avoid)
    # Girişler.
    entrances_map: dict[uuid.UUID, list[PlaceEntrance]] = {}
    for p in places:
        rows = (
            await session.scalars(
                select(PlaceEntrance).where(
                    PlaceEntrance.place_id == p.id, PlaceEntrance.is_active.is_(True)
                )
            )
        ).all()
        entrances_map[p.id] = list(rows)

    # Profil.
    profile = route.profile_snapshot or {}
    needs = profile.get("needs", []) if isinstance(profile, dict) else []
    if "no_stairs" in needs:
        no_stairs = True

    # Aday mekânları başlangıç/bitiş arasına göre sırala.
    def dist_to_origin(p: Place) -> float:
        return _haversine(
            route.origin_latitude,
            route.origin_longitude,
            p.latitude,
            p.longitude,
        )

    places_sorted = sorted(places, key=dist_to_origin)
    # En fazla 5 mekân.
    places_sorted = places_sorted[:5]

    steps: list[RouteStep] = []
    order = 1
    # Başlangıç adımı.
    first = RouteStep(
        route_id=route.id,
        step_order=order,
        instruction="Başlangıç noktasından yola çıkın.",
        distance_m=0.0,
        duration_s=0,
        accessibility_note=None,
    )
    steps.append(first)
    order += 1

    total_dist = 0.0
    prev_lat, prev_lon = route.origin_latitude, route.origin_longitude
    for p in places_sorted:
        # Giriş seçimi.
        chosen_entrance = None
        for ent in entrances_map.get(p.id, []):
            if no_stairs:
                # merdivenli girişleri atla: feature kontrolü basitçe isim ile.
                if "stairs" in (ent.name or "").lower():
                    continue
            chosen_entrance = ent
            break
        if chosen_entrance is None and entrances_map.get(p.id):
            chosen_entrance = entrances_map[p.id][0]
        # no_stairs ve rampa/asansör önceliği: girişte rampa/asansör olmalı.
        if no_stairs and prefer_ramp:
            has_ramp = any(
                "ramp" in (e.name or "").lower() or "asansör" in (e.name or "").lower()
                for e in entrances_map.get(p.id, [])
            )
            if not has_ramp and entrances_map.get(p.id):
                continue
        d = _haversine(prev_lat, prev_lon, p.latitude, p.longitude)
        total_dist += d
        note = None
        if no_stairs:
            note = "Merdivensiz rota."
        step = RouteStep(
            route_id=route.id,
            step_order=order,
            instruction=f"{p.name} mekânına ilerleyin.",
            distance_m=round(d, 1),
            duration_s=int(d / 1.3),
            place_id=p.id,
            entrance_id=chosen_entrance.id if chosen_entrance else None,
            accessibility_note=note,
        )
        steps.append(step)
        order += 1
        prev_lat, prev_lon = p.latitude, p.longitude

    # Bitiş adımı.
    d_end = _haversine(prev_lat, prev_lon, route.destination_latitude, route.destination_longitude)
    total_dist += d_end
    steps.append(
        RouteStep(
            route_id=route.id,
            step_order=order,
            instruction="Hedefe ulaştınız.",
            distance_m=round(d_end, 1),
            duration_s=int(d_end / 1.3),
            accessibility_note=None,
        )
    )
    return steps


async def create_route(
    session: AsyncSession, user: User | None, payload: RouteCreate
) -> RouteRequest:
    route = RouteRequest(
        user_id=getattr(user, "id", None),
        origin_latitude=payload.origin_latitude,
        origin_longitude=payload.origin_longitude,
        destination_latitude=payload.destination_latitude,
        destination_longitude=payload.destination_longitude,
        profile_snapshot={"needs": payload.profile},
        status="ready",
    )
    session.add(route)
    await session.flush()
    steps = await _build_steps(session, route)
    for s in steps:
        session.add(s)
    await session.commit()
    await session.refresh(route)
    return route


async def list_routes(session: AsyncSession, user: User) -> list[RouteRequest]:
    rows = (
        await session.scalars(
            select(RouteRequest)
            .where(RouteRequest.user_id == user.id, RouteRequest.deleted_at.is_(None))
            .order_by(RouteRequest.created_at.desc())
        )
    ).all()
    return list(rows)


async def get_route(
    session: AsyncSession, user: User, route_id: uuid.UUID
) -> RouteRequest | None:
    route = await session.get(RouteRequest, route_id)
    if route is None or route.deleted_at is not None:
        return None
    if route.user_id is not None and route.user_id != user.id:
        return None
    return route


async def add_feedback(
    session: AsyncSession, user: User, route: RouteRequest, payload
) -> None:
    from app.models import AuditLog

    log = AuditLog(
        actor_id=user.id,
        action="route_feedback",
        target_type="route",
        target_id=str(route.id),
        meta={"rating": payload.rating, "comment": payload.comment},
    )
    session.add(log)
    await session.commit()


async def build_options(session: AsyncSession, route: RouteRequest) -> list:
    # Varsayılan.
    default_steps = await _build_steps(session, route, no_stairs=False, prefer_ramp=False)
    # Engelsiz.
    accessible_steps = await _build_steps(session, route, no_stairs=True, prefer_ramp=True)
    # Mesafe toplamı.
    def _sum(steps):
        return sum((s.distance_m or 0.0) for s in steps), sum((s.duration_s or 0) for s in steps)

    d0, t0 = _sum(default_steps)
    d1, t1 = _sum(accessible_steps)
    from app.modules.routes.schemas import RouteOption, RouteStepOut

    opts = [
        RouteOption(
            variant="default",
            steps=[RouteStepOut.model_validate(s) for s in default_steps],
            distance_m=round(d0, 1),
            duration_s=t0,
            data_status="user_reported",
        ),
        RouteOption(
            variant="accessible",
            steps=[RouteStepOut.model_validate(s) for s in accessible_steps],
            distance_m=round(d1, 1),
            duration_s=t1,
            data_status="user_reported",
        ),
    ]
    return opts


async def replan(
    session: AsyncSession,
    user: User | None,
    route: RouteRequest,
    payload: RouteReplanIn,
) -> RouteRequest:
    avoid = set(payload.avoid_place_ids or [])
    # Aktif engellerin etkilediği mekânları topla.
    barriers = await _active_barriers(session, datetime.now(UTC))
    for b in barriers:
        if b.place_id is not None:
            avoid.add(b.place_id)
    new_route = RouteRequest(
        user_id=getattr(user, "id", None),
        origin_latitude=route.origin_latitude,
        origin_longitude=route.origin_longitude,
        destination_latitude=route.destination_latitude,
        destination_longitude=route.destination_longitude,
        profile_snapshot=route.profile_snapshot,
        status="ready",
        parent_route_id=route.id,
        variant="accessible",
    )
    session.add(new_route)
    await session.flush()
    steps = await _build_steps(session, new_route, avoid_places=avoid, no_stairs=True, prefer_ramp=True)
    for s in steps:
        session.add(s)
    await session.commit()
    await session.refresh(new_route)
    return new_route
