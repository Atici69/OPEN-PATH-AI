from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.modules.auth.deps import CurrentUser
from app.modules.barriers import service
from app.modules.barriers.schemas import (
    BarrierCreate,
    BarrierListOut,
    BarrierOut,
    BarrierResolve,
)

router = APIRouter(prefix="/barriers", tags=["barriers"])

SessionDep = Depends(get_session)


def _session(dep=SessionDep) -> AsyncSession:  # type: ignore[no-untyped-def]
    return dep


@router.post("", response_model=BarrierOut, status_code=status.HTTP_201_CREATED)
async def create_barrier(
    payload: BarrierCreate,
    user: CurrentUser,
    session: AsyncSession = SessionDep,
) -> BarrierOut:
    try:
        barrier = await service.create_barrier(session, user, payload)
    except service.BarrierError as error:
        raise HTTPException(status_code=error.status_code, detail=error.message) from error
    return BarrierOut.model_validate(barrier)


@router.get("", response_model=BarrierListOut)
async def list_barriers(
    session: AsyncSession = SessionDep,
    bbox: str | None = Query(default=None),
    place_id: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
) -> BarrierListOut:
    items = await service.list_barriers(session, bbox=bbox, place_id=place_id, limit=limit)
    return BarrierListOut(items=[BarrierOut.model_validate(b) for b in items])


@router.get("/{barrier_id}", response_model=BarrierOut)
async def get_barrier(barrier_id: str, session: AsyncSession = SessionDep) -> BarrierOut:
    try:
        parsed = uuid.UUID(barrier_id)
    except ValueError as error:
        raise HTTPException(status_code=404, detail="Engel bulunamadı.") from error
    barrier = await service.get_barrier(session, parsed)
    if barrier is None:
        raise HTTPException(status_code=404, detail="Engel bulunamadı.")
    return BarrierOut.model_validate(barrier)


@router.patch("/{barrier_id}/resolve", response_model=BarrierOut)
async def resolve_barrier(
    barrier_id: str,
    payload: BarrierResolve,
    user: CurrentUser,
    session: AsyncSession = SessionDep,
) -> BarrierOut:
    try:
        parsed = uuid.UUID(barrier_id)
    except ValueError as error:
        raise HTTPException(status_code=404, detail="Engel bulunamadı.") from error
    barrier = await service.get_barrier(session, parsed)
    if barrier is None:
        raise HTTPException(status_code=404, detail="Engel bulunamadı.")
    try:
        updated = await service.resolve_barrier(session, user, barrier, payload)
    except service.BarrierError as error:
        raise HTTPException(status_code=error.status_code, detail=error.message) from error
    return BarrierOut.model_validate(updated)
