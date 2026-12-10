from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import User
from app.models.barriers import BarrierReport
from app.models.places import Place, PlaceEntrance
from app.modules.barriers.schemas import BARRIER_TYPES, BarrierCreateIn, BarrierResolveIn

ORG_ROLES = {"org_staff", "org_admin", "city_admin", "platform_admin"}
GLOBAL_ADMIN_ROLES = {"city_admin", "platform_admin"}


class BarrierError(Exception):
    def __init__(self, message: str, status_code: int) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _can_manage(user: User) -> bool:
    return user.role in ORG_ROLES


def _owns_place(user: User, place: Place) -> bool:
    if user.role in GLOBAL_ADMIN_ROLES:
        return True
    if place.organization_id is None:
        return user.role in ORG_ROLES
    return place.organization_id == user.organization_id


def _is_expired(barrier: BarrierReport, now: datetime) -> bool:
    if barrier.expected_resolution_at is None:
        return False
    aware = barrier.expected_resolution_at
    if aware.tzinfo is None:
        aware = aware.replace(tzinfo=UTC)
    return aware < now


async def create_barrier(
    session: AsyncSession, user: User | None, data: BarrierCreateIn
) -> BarrierReport:
    if data.barrier_type not in BARRIER_TYPES:
        raise BarrierError("Geçersiz engel türü.", 400)

    place_id = data.place_id
    if place_id is not None:
        place = await session.get(Place, place_id)
        if place is None or place.deleted_at is not None:
            raise BarrierError("Mekân bulunamadı.", 404)

    if data.entrance_id is not None:
        entrance = await session.get(PlaceEntrance, data.entrance_id)
        if entrance is None or entrance.deleted_at is not None:
            raise BarrierError("Giriş bulunamadı.", 404)
        if place_id is not None and entrance.place_id != place_id:
            raise BarrierError("Giriş bu mekâna ait değil.", 400)
        # Girişe bağlı engel, mekân ilişkisini de taşımalı; böylece kurum yetkisi
        # ve alternatif rota elemesi giriş seviyesindeki bildirimlerde de çalışır.
        place_id = entrance.place_id

    if data.latitude is None and place_id is None:
        raise BarrierError("Konum veya mekân gerekli.", 400)

    barrier = BarrierReport(
        reporter_id=user.id if user is not None else None,
        place_id=place_id,
        entrance_id=data.entrance_id,
        latitude=data.latitude,
        longitude=data.longitude,
        barrier_type=data.barrier_type,
        description=data.description,
        severity=data.severity,
        status="active",
        expected_resolution_at=data.expected_resolution_at,
    )
    session.add(barrier)
    await session.commit()
    await session.refresh(barrier)
    return barrier


async def list_barriers(
    session: AsyncSession,
    *,
    min_lat: float | None = None,
    max_lat: float | None = None,
    min_lon: float | None = None,
    max_lon: float | None = None,
    place_id: uuid.UUID | None = None,
    status_filter: str | None = "active",
    limit: int = 100,
) -> list[BarrierReport]:
    now = datetime.now(UTC)
    stmt = select(BarrierReport).where(BarrierReport.deleted_at.is_(None))
    if status_filter is not None:
        stmt = stmt.where(BarrierReport.status == status_filter)
    if place_id is not None:
        stmt = stmt.where(BarrierReport.place_id == place_id)
    if min_lat is not None:
        stmt = stmt.where(BarrierReport.latitude >= min_lat)
    if max_lat is not None:
        stmt = stmt.where(BarrierReport.latitude <= max_lat)
    if min_lon is not None:
        stmt = stmt.where(BarrierReport.longitude >= min_lon)
    if max_lon is not None:
        stmt = stmt.where(BarrierReport.longitude <= max_lon)
    stmt = stmt.order_by(BarrierReport.created_at.desc()).limit(limit)
    rows = (await session.scalars(stmt)).all()
    result: list[BarrierReport] = []
    for row in rows:
        if row.status == "active" and _is_expired(row, now):
            row.status = "expired"
            await session.commit()
            await session.refresh(row)
        if status_filter is None or row.status == status_filter:
            result.append(row)
    return result


async def get_barrier(session: AsyncSession, barrier_id: uuid.UUID) -> BarrierReport | None:
    barrier = await session.get(BarrierReport, barrier_id)
    if barrier is None or barrier.deleted_at is not None:
        return None
    return barrier


async def resolve_barrier(
    session: AsyncSession, user: User, barrier: BarrierReport, data: BarrierResolveIn
) -> BarrierReport:
    if not _can_manage(user):
        raise BarrierError("Bu işlem için yetki yok.", 403)

    if barrier.place_id is None:
        # Kuruma bağlanmamış koordinat bildirimlerinde kurum yöneticisi kapsamı
        # belirleyemez; yalnızca şehir/platform yöneticileri çözümleyebilir.
        if user.role not in GLOBAL_ADMIN_ROLES:
            raise BarrierError("Bu konumdaki engeli çözme yetkiniz yok.", 403)
    else:
        place = await session.get(Place, barrier.place_id)
        if place is None or place.deleted_at is not None or not _owns_place(user, place):
            raise BarrierError("Bu mekândaki engeli çözme yetkiniz yok.", 403)

    barrier.status = data.status
    barrier.resolved_at = datetime.now(UTC)
    barrier.resolved_by = user.id
    if data.note:
        barrier.description = (barrier.description or "") + f" [Çözüm: {data.note}]"
    await session.commit()
    await session.refresh(barrier)
    return barrier
