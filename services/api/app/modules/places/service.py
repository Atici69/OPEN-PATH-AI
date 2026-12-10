from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import User
from app.models.places import (
    AccessFeature,
    AccessStatusHistory,
    EvidenceRecord,
    Place,
    PlaceEntrance,
)
from app.modules.places.schemas import (
    ACCESS_STATUSES,
    EntranceIn,
    EntranceUpdate,
    EvidenceIn,
    FeatureIn,
    FeatureUpdate,
    PlaceIn,
    PlaceUpdate,
    VerifyIn,
)

ORG_ROLES = {"org_staff", "org_admin", "city_admin", "platform_admin"}
ADMIN_ROLES = {"city_admin", "platform_admin"}


class PlaceError(Exception):
    def __init__(self, message: str, status_code: int) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _can_manage(user: User) -> bool:
    return user.role in ORG_ROLES


def _owns(user: User, place: Place) -> bool:
    if user.role in ADMIN_ROLES:
        return True
    if place.organization_id is None:
        return False
    return bool(place.organization_id == user.organization_id)


async def create_place(session: AsyncSession, user: User, data: PlaceIn) -> Place:
    if not _can_manage(user):
        raise PlaceError("Bu işlem için yetki yok.", 403)
    if user.role not in ADMIN_ROLES and user.organization_id is None:
        raise PlaceError("Mekân oluşturmak için bir kuruma bağlı olmalısınız.", 403)
    if (
        data.organization_id is not None
        and user.role not in ADMIN_ROLES
        and data.organization_id != user.organization_id
    ):
        raise PlaceError("Başka bir kurum adına mekân oluşturamazsınız.", 403)
    place = Place(
        organization_id=(
            data.organization_id if data.organization_id is not None else user.organization_id
        ),
        name=data.name,
        description=data.description,
        category=data.category,
        address=data.address,
        city=data.city,
        country_code=data.country_code,
        latitude=data.latitude,
        longitude=data.longitude,
        website=data.website,
        phone=data.phone,
    )
    session.add(place)
    await session.commit()
    await session.refresh(place)
    return place


async def get_place(session: AsyncSession, place_id: uuid.UUID) -> Place | None:
    return await session.get(Place, place_id)


async def list_places(
    session: AsyncSession,
    *,
    city: str | None = None,
    category: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[Place], int]:
    stmt = select(Place).where(Place.is_active.is_(True), Place.deleted_at.is_(None))
    count_stmt = select(func.count()).select_from(Place).where(
        Place.is_active.is_(True), Place.deleted_at.is_(None)
    )
    if city:
        stmt = stmt.where(Place.city == city)
        count_stmt = count_stmt.where(Place.city == city)
    if category:
        stmt = stmt.where(Place.category == category)
        count_stmt = count_stmt.where(Place.category == category)
    total = (await session.scalar(count_stmt)) or 0
    rows = (
        await session.scalars(
            stmt.order_by(Place.created_at.desc()).limit(limit).offset(offset)
        )
    ).all()
    return list(rows), int(total)


async def update_place(session: AsyncSession, user: User, place: Place, data: PlaceUpdate) -> Place:
    if not _can_manage(user):
        raise PlaceError("Bu işlem için yetki yok.", 403)
    if not _owns(user, place):
        raise PlaceError("Bu mekânı düzenleme yetkiniz yok.", 403)
    if data.name is not None:
        place.name = data.name
    if data.description is not None:
        place.description = data.description
    if data.category is not None:
        place.category = data.category
    if data.address is not None:
        place.address = data.address
    if data.city is not None:
        place.city = data.city
    if data.country_code is not None:
        place.country_code = data.country_code
    if data.latitude is not None:
        place.latitude = data.latitude
    if data.longitude is not None:
        place.longitude = data.longitude
    if data.website is not None:
        place.website = data.website
    if data.phone is not None:
        place.phone = data.phone
    if data.is_active is not None:
        place.is_active = data.is_active
    await session.commit()
    await session.refresh(place)
    return place


# --- Girişler ---

async def create_entrance(
    session: AsyncSession, user: User, place: Place, data: EntranceIn
) -> PlaceEntrance:
    if not _can_manage(user):
        raise PlaceError("Bu işlem için yetki yok.", 403)
    if not _owns(user, place):
        raise PlaceError("Bu mekânı düzenleme yetkiniz yok.", 403)
    entrance = PlaceEntrance(
        place_id=place.id,
        name=data.name,
        description=data.description,
        latitude=data.latitude,
        longitude=data.longitude,
        is_public=data.is_public,
    )
    session.add(entrance)
    await session.commit()
    await session.refresh(entrance)
    return entrance


async def list_entrances(session: AsyncSession, place_id: uuid.UUID) -> list[PlaceEntrance]:
    rows = (
        await session.scalars(
            select(PlaceEntrance).where(
                PlaceEntrance.place_id == place_id,
                PlaceEntrance.deleted_at.is_(None),
                PlaceEntrance.is_active.is_(True),
                PlaceEntrance.is_public.is_(True),
            )
        )
    ).all()
    return list(rows)


async def get_entrance(session: AsyncSession, entrance_id: uuid.UUID) -> PlaceEntrance | None:
    return await session.get(PlaceEntrance, entrance_id)


async def update_entrance(
    session: AsyncSession, user: User, entrance: PlaceEntrance, data: EntranceUpdate
) -> PlaceEntrance:
    if not _can_manage(user):
        raise PlaceError("Bu işlem için yetki yok.", 403)
    place = await get_place(session, entrance.place_id)
    if place is None or not _owns(user, place):
        raise PlaceError("Bu girişi düzenleme yetkiniz yok.", 403)
    if data.name is not None:
        entrance.name = data.name
    if data.description is not None:
        entrance.description = data.description
    if data.latitude is not None:
        entrance.latitude = data.latitude
    if data.longitude is not None:
        entrance.longitude = data.longitude
    if data.is_public is not None:
        entrance.is_public = data.is_public
    if data.is_active is not None:
        entrance.is_active = data.is_active
    await session.commit()
    await session.refresh(entrance)
    return entrance


# --- Erişim özellikleri ---

async def create_feature(
    session: AsyncSession, user: User, place: Place, data: FeatureIn
) -> AccessFeature:
    if not _can_manage(user):
        raise PlaceError("Bu işlem için yetki yok.", 403)
    if not _owns(user, place):
        raise PlaceError("Bu mekânı düzenleme yetkiniz yok.", 403)
    if data.entrance_id is not None:
        entrance = await get_entrance(session, data.entrance_id)
        if entrance is None or entrance.place_id != place.id:
            raise PlaceError("Giriş bu mekâna ait değil.", 400)
    feature = AccessFeature(
        place_id=place.id,
        entrance_id=data.entrance_id,
        feature_type=data.feature_type,
        status=data.status,
        description=data.description,
        measurements=data.measurements,
    )
    session.add(feature)
    await session.commit()
    await session.refresh(feature)
    return feature


async def list_features(session: AsyncSession, place_id: uuid.UUID) -> list[AccessFeature]:
    rows = (
        await session.scalars(
            select(AccessFeature).where(
                AccessFeature.place_id == place_id,
                AccessFeature.deleted_at.is_(None),
                AccessFeature.is_active.is_(True),
            )
        )
    ).all()
    return list(rows)


async def get_feature(session: AsyncSession, feature_id: uuid.UUID) -> AccessFeature | None:
    return await session.get(AccessFeature, feature_id)


async def update_feature(
    session: AsyncSession, user: User, feature: AccessFeature, data: FeatureUpdate
) -> AccessFeature:
    if not _can_manage(user):
        raise PlaceError("Bu işlem için yetki yok.", 403)
    place = await get_place(session, feature.place_id)
    if place is None or not _owns(user, place):
        raise PlaceError("Bu özelliği düzenleme yetkiniz yok.", 403)
    if data.entrance_id is not None:
        entrance = await get_entrance(session, data.entrance_id)
        if entrance is None or entrance.place_id != feature.place_id:
            raise PlaceError("Giriş bu mekâna ait değil.", 400)
        feature.entrance_id = data.entrance_id
    if data.feature_type is not None:
        feature.feature_type = data.feature_type
    if data.status is not None:
        feature.status = data.status
    if data.description is not None:
        feature.description = data.description
    if data.measurements is not None:
        feature.measurements = data.measurements
    if data.is_active is not None:
        feature.is_active = data.is_active
    await session.commit()
    await session.refresh(feature)
    return feature


# --- Kanıt (evidence) ---

VERIFIER_ROLES = {"city_admin", "platform_admin", "org_admin"}


def _can_verify(user: User, place: Place) -> bool:
    if user.role in ADMIN_ROLES:
        return True
    return (
        user.role == "org_admin"
        and place.organization_id is not None
        and place.organization_id == user.organization_id
    )


async def create_evidence(
    session: AsyncSession, user: User, place: Place, data: EvidenceIn
) -> EvidenceRecord:
    if data.entrance_id is not None:
        entrance = await get_entrance(session, data.entrance_id)
        if entrance is None or entrance.place_id != place.id:
            raise PlaceError("Giriş bu mekâna ait değil.", 400)
    if data.feature_id is not None:
        feature = await get_feature(session, data.feature_id)
        if feature is None or feature.place_id != place.id:
            raise PlaceError("Özellik bu mekâna ait değil.", 400)
        if (
            data.entrance_id is not None
            and feature.entrance_id is not None
            and feature.entrance_id != data.entrance_id
        ):
            raise PlaceError("Kanıtın girişi, erişim özelliğinin girişiyle eşleşmiyor.", 400)
    observed = data.observed_at if data.observed_at is not None else datetime.now(UTC)
    record = EvidenceRecord(
        place_id=place.id,
        entrance_id=data.entrance_id,
        feature_id=data.feature_id,
        source_type=data.source_type,
        source_reference=data.source_reference,
        description=data.description,
        submitted_by=user.id,
        observed_at=observed,
        expires_at=data.expires_at,
        verification_status="pending",
    )
    session.add(record)
    await session.commit()
    await session.refresh(record)
    return record


async def list_evidence(session: AsyncSession, place_id: uuid.UUID) -> list[EvidenceRecord]:
    rows = (
        await session.scalars(
            select(EvidenceRecord)
            .where(EvidenceRecord.place_id == place_id)
            .order_by(EvidenceRecord.created_at.desc())
        )
    ).all()
    return list(rows)


async def get_evidence(session: AsyncSession, evidence_id: uuid.UUID) -> EvidenceRecord | None:
    return await session.get(EvidenceRecord, evidence_id)


async def verify_evidence(
    session: AsyncSession, user: User, record: EvidenceRecord, data: VerifyIn
) -> EvidenceRecord:
    place = await get_place(session, record.place_id)
    if place is None or not _can_verify(user, place):
        raise PlaceError("Bu kanıtı doğrulama yetkiniz yok.", 403)
    if data.verification_status not in ("verified", "rejected", "outdated"):
        raise PlaceError("Geçersiz doğrulama durumu.", 400)
    record.verification_status = data.verification_status
    record.verified_by = user.id
    record.verified_at = datetime.now(UTC)
    await session.commit()
    await session.refresh(record)

    # Her doğrulama geçişinde özellik durumu yeniden hesaplanır.
    if record.feature_id is not None:
        await recompute_feature_status(
            session, record.feature_id, user.id, record.id, data.reason
        )
    return record


# --- Durum motoru ---

STATUS_PRIORITY = {
    "inaccessible": 0,
    "partially_accessible": 1,
    "accessible": 2,
}


async def recompute_feature_status(
    session: AsyncSession,
    feature_id: uuid.UUID,
    changed_by: uuid.UUID | None,
    evidence_id: uuid.UUID | None,
    reason: str | None = None,
) -> None:
    feature = await get_feature(session, feature_id)
    if feature is None:
        return
    now = datetime.now(UTC)
    rows = (
        await session.scalars(
            select(EvidenceRecord).where(
                EvidenceRecord.feature_id == feature_id,
                EvidenceRecord.verification_status == "verified",
            )
        )
    ).all()

    def _aware(value: datetime | None) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value

    # Süresi geçmiş kanıtları çıkar.
    valid = []
    for r in rows:
        ea = _aware(r.expires_at)
        if ea is None or ea > now:
            valid.append(r)
    observed = []
    for r in valid:
        oa = _aware(r.observed_at)
        if oa is not None and oa <= now:
            observed.append(r)

    previous = feature.status
    new_status = "unknown"
    if not observed:
        # Doğrulanmamış bildirim var mı?
        pending = (
            await session.scalars(
                select(EvidenceRecord).where(
                    EvidenceRecord.feature_id == feature_id,
                    EvidenceRecord.verification_status == "pending",
                )
            )
        ).all()
        if pending:
            new_status = "pending_verification"
        else:
            new_status = "unknown"
    else:
        implied: set[str] = set()
        for r in observed:
            text = (r.description or "").lower()
            if "geçici" in text or "temporary" in text or "closed" in text:
                implied.add("temporarily_closed")
            elif "tadilat" in text or "reconstruction" in text or "repair" in text:
                implied.add("under_reconstruction")
            elif "erişilemez" in text or "inaccessible" in text:
                implied.add("inaccessible")
            elif "kısmen" in text or "partial" in text:
                implied.add("partially_accessible")
            elif "erişilebilir" in text or "accessible" in text:
                implied.add("accessible")
        if len(implied) > 1:
            new_status = "conflicting"
        elif len(implied) == 1:
            new_status = next(iter(implied))
        else:
            new_status = previous if previous in ACCESS_STATUSES else "unknown"

    # Çelişki: birden fazla doğrulanmış kanıt farklı durumlar iddia ediyorsa.
    if new_status != "conflicting" and len(observed) >= 2:
        implied_all: set[str] = set()
        for r in observed:
            text = (r.description or "").lower()
            if "geçici" in text or "temporary" in text or "closed" in text:
                implied_all.add("temporarily_closed")
            elif "tadilat" in text or "reconstruction" in text or "repair" in text:
                implied_all.add("under_reconstruction")
            elif "erişilemez" in text or "inaccessible" in text:
                implied_all.add("inaccessible")
            elif "kısmen" in text or "partial" in text:
                implied_all.add("partially_accessible")
            elif "erişilebilir" in text or "accessible" in text:
                implied_all.add("accessible")
        if len(implied_all) > 1:
            new_status = "conflicting"

    if new_status != previous:
        feature.status = new_status
        history = AccessStatusHistory(
            place_id=feature.place_id,
            entrance_id=feature.entrance_id,
            feature_id=feature.id,
            previous_status=previous,
            new_status=new_status,
            reason=reason or "Kanıt doğrulaması sonrası yeniden hesaplama",
            evidence_id=evidence_id,
            changed_by=changed_by,
        )
        session.add(history)
        await session.commit()
        await session.refresh(feature)
