import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.modules.auth.deps import CurrentUser
from app.modules.places import service
from app.modules.places.schemas import (
    EntranceIn,
    EntranceOut,
    EntranceUpdate,
    EvidenceIn,
    EvidenceOut,
    FeatureIn,
    FeatureOut,
    FeatureUpdate,
    PlaceIn,
    PlaceListOut,
    PlaceOut,
    PlaceUpdate,
    VerifyIn,
)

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


# --- Girişler ---

@router.get("/{place_id}/entrances", response_model=list[EntranceOut])
async def list_entrances(place_id: str, session: SessionDep) -> list[EntranceOut]:
    try:
        parsed = uuid.UUID(place_id)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Mekân bulunamadı."
        ) from error
    place = await service.get_place(session, parsed)
    if place is None or place.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mekân bulunamadı.")
    items = await service.list_entrances(session, parsed)
    return [EntranceOut.model_validate(item) for item in items]


@router.post(
    "/{place_id}/entrances", response_model=EntranceOut, status_code=status.HTTP_201_CREATED
)
async def create_entrance(
    place_id: str, payload: EntranceIn, user: CurrentUser, session: SessionDep
) -> EntranceOut:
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
        entrance = await service.create_entrance(session, user, place, payload)
    except service.PlaceError as error:
        raise _to_http(error) from error
    return EntranceOut.model_validate(entrance)


@router.patch("/entrances/{entrance_id}", response_model=EntranceOut)
async def update_entrance(
    entrance_id: str, payload: EntranceUpdate, user: CurrentUser, session: SessionDep
) -> EntranceOut:
    try:
        parsed = uuid.UUID(entrance_id)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Giriş bulunamadı."
        ) from error
    entrance = await service.get_entrance(session, parsed)
    if entrance is None or entrance.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Giriş bulunamadı.")
    try:
        updated = await service.update_entrance(session, user, entrance, payload)
    except service.PlaceError as error:
        raise _to_http(error) from error
    return EntranceOut.model_validate(updated)


# --- Erişim özellikleri ---

@router.get("/{place_id}/features", response_model=list[FeatureOut])
async def list_features(place_id: str, session: SessionDep) -> list[FeatureOut]:
    try:
        parsed = uuid.UUID(place_id)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Mekân bulunamadı."
        ) from error
    place = await service.get_place(session, parsed)
    if place is None or place.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mekân bulunamadı.")
    items = await service.list_features(session, parsed)
    return [FeatureOut.model_validate(item) for item in items]


@router.post("/{place_id}/features", response_model=FeatureOut, status_code=status.HTTP_201_CREATED)
async def create_feature(
    place_id: str, payload: FeatureIn, user: CurrentUser, session: SessionDep
) -> FeatureOut:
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
        feature = await service.create_feature(session, user, place, payload)
    except service.PlaceError as error:
        raise _to_http(error) from error
    return FeatureOut.model_validate(feature)


@router.patch("/features/{feature_id}", response_model=FeatureOut)
async def update_feature(
    feature_id: str, payload: FeatureUpdate, user: CurrentUser, session: SessionDep
) -> FeatureOut:
    try:
        parsed = uuid.UUID(feature_id)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Özellik bulunamadı."
        ) from error
    feature = await service.get_feature(session, parsed)
    if feature is None or feature.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Özellik bulunamadı.")
    try:
        updated = await service.update_feature(session, user, feature, payload)
    except service.PlaceError as error:
        raise _to_http(error) from error
    return FeatureOut.model_validate(updated)


# --- Kanıt (evidence) ---

@router.get("/{place_id}/evidence", response_model=list[EvidenceOut])
async def list_evidence(place_id: str, session: SessionDep) -> list[EvidenceOut]:
    try:
        parsed = uuid.UUID(place_id)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Mekân bulunamadı."
        ) from error
    place = await service.get_place(session, parsed)
    if place is None or place.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mekân bulunamadı.")
    items = await service.list_evidence(session, parsed)
    return [EvidenceOut.model_validate(item) for item in items]


@router.post(
    "/{place_id}/evidence", response_model=EvidenceOut, status_code=status.HTTP_201_CREATED
)
async def create_evidence(
    place_id: str, payload: EvidenceIn, user: CurrentUser, session: SessionDep
) -> EvidenceOut:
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
        record = await service.create_evidence(session, user, place, payload)
    except service.PlaceError as error:
        raise _to_http(error) from error
    return EvidenceOut.model_validate(record)


@router.patch("/evidence/{evidence_id}/verify", response_model=EvidenceOut)
async def verify_evidence(
    evidence_id: str, payload: VerifyIn, user: CurrentUser, session: SessionDep
) -> EvidenceOut:
    try:
        parsed = uuid.UUID(evidence_id)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Kanıt bulunamadı."
        ) from error
    record = await service.get_evidence(session, parsed)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kanıt bulunamadı.")
    try:
        updated = await service.verify_evidence(session, user, record, payload)
    except service.PlaceError as error:
        raise _to_http(error) from error
    return EvidenceOut.model_validate(updated)


@router.post("/{place_id}/reports", response_model=EvidenceOut, status_code=status.HTTP_201_CREATED)
async def report_place(
    place_id: str, payload: EvidenceIn, user: CurrentUser, session: SessionDep
) -> EvidenceOut:
    try:
        parsed = uuid.UUID(place_id)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Mekân bulunamadı."
        ) from error
    place = await service.get_place(session, parsed)
    if place is None or place.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mekân bulunamadı.")
    payload.source_type = "user_report"
    try:
        record = await service.create_evidence(session, user, place, payload)
    except service.PlaceError as error:
        raise _to_http(error) from error
    return EvidenceOut.model_validate(record)


# --- Durum geçmişi ---

@router.get("/{place_id}/history")
async def place_history(place_id: str, session: SessionDep) -> list[dict[str, Any]]:
    try:
        parsed = uuid.UUID(place_id)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Mekân bulunamadı."
        ) from error
    place = await service.get_place(session, parsed)
    if place is None or place.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mekân bulunamadı.")
    from sqlalchemy import select as _select

    from app.models.places import AccessStatusHistory

    rows = (
        await session.scalars(
            _select(AccessStatusHistory)
            .where(AccessStatusHistory.place_id == parsed)
            .order_by(AccessStatusHistory.created_at.desc())
        )
    ).all()
    return [
        {
            "id": str(r.id),
            "place_id": str(r.place_id),
            "entrance_id": str(r.entrance_id) if r.entrance_id else None,
            "feature_id": str(r.feature_id) if r.feature_id else None,
            "previous_status": r.previous_status,
            "new_status": r.new_status,
            "reason": r.reason,
            "evidence_id": str(r.evidence_id) if r.evidence_id else None,
            "changed_by": str(r.changed_by) if r.changed_by else None,
            "created_at": r.created_at,
        }
        for r in rows
    ]
