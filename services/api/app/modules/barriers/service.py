from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import User
from app.models.barriers import BarrierReport
from app.modules.barriers.schemas import BARRIER_TYPES, SEVERITIES, BarrierCreate, BarrierResolve

ORG_ROLES = {"org_staff", "org_admin", "city_admin", "platform_admin"}
ADMIN_ROLES = {"city_admin", "platform_admin"}


class BarrierError(Exception):
    def __init__(self, message: str, status_code: int) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


async def create_barrier(
    session: AsyncSession, user: User, data: BarrierCreate
) -> BarrierReport:
    if data.barrier_type not in BARRIER_TYPES:
        raise BarrierError("Geçersiz engel türü.", 400)
    if data.severity not in SEVERITIES:
        raise BarrierError("Geçersiz şiddet.", 400)
    if data.place_id is None and (data.latitude is None or data.longitude is None):
        raise BarrierError("Konum veya mekân gerekli.", 400)
    # Hız sınırı (DEMO: bellek içi sayaç yok; not olarak audit log).
    barrier = BarrierReport(
        reporter_id=user.id,
        place_id=data.place_id,
        entrance_id=data.entrance_id,
        latitude=data.latitude,
        longitude=data.longitude,
        barrier_type=data.barrier_type,
        description=data.description,
        severity=data.severity,
        expected_resolution_at=data.expected_resolution_at,
    )
    session.add(barrier)
    await session.commit()
    await session.refresh(barrier)
    return barrier


async def get_barrier(session: AsyncSession, barrier_id: uuid.UUID) -> BarrierReport | None:
    return await session.get(BarrierReport, barrier_id)


def _is_expired(barrier: BarrierReport, now: datetime) -> bool:
    if barrier.status != "active":
        return False
    if barrier.expected_resolution_at is None:
        return False
    er = barrier.expected_resolution_at
    if er.tzinfo is None:
        er = er.replace(tzinfo=UTC)
    return er <= now


def _effective_status(barrier: BarrierReport, now: datetime) -> str:
    if barrier.status == "active" and _is_expired(barrier, now):
        return "expired"
    return barrier.status


async def list_barriers(
    session: AsyncSession,
    *,
    bbox: str | None = None,
    place_id: str | None = None,
    limit: int = 50,
) -> list[BarrierReport]:
    now = datetime.now(UTC)
    stmt = select(BarrierReport).where(BarrierReport.deleted_at.is_(None))
    if place_id:
        try:
            pid = uuid.UUID(place_id)
        except ValueError:
            return []
        stmt = stmt.where(BarrierReport.place_id == pid)
    rows = (await session.scalars(stmt.order_by(BarrierReport.created_at.desc()).limit(limit))).all()
    out = []
    for b in rows:
        if _effective_status(b, now) != "active":
            continue
        if bbox:
            try:
                parts = [float(x) for x in bbox.split(",")]
                if len(parts) == 4:
                    min_lat, min_lon, max_lat, max_lon = parts
                    if b.latitude is None or b.longitude is None:
                        continue
                    if not (min_lat <= b.latitude <= max_lat and min_lon <= b.longitude <= max_lon):
                        continue
            except ValueError:
                pass
        out.append(b)
    return out


async def resolve_barrier(
    session: AsyncSession, user: User, barrier: BarrierReport, data: BarrierResolve
) -> BarrierReport:
    if user.role not in ORG_ROLES:
        raise BarrierError("Bu işlem için yetki yok.", 403)
    if data.status not in STATUSES:
        raise BarrierError("Geçersiz durum.", 400)
    barrier.status = data.status
    if data.status in ("resolved",):
        barrier.resolved_at = datetime.now(UTC)
        barrier.resolved_by = user.id
    await session.commit()
    await session.refresh(barrier)
    return barrier
