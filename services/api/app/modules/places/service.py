from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import User
from app.models.places import AccessFeature, Place, PlaceEntrance
from app.modules.places.schemas import (
    EntranceIn,
    EntranceUpdate,
    FeatureIn,
    FeatureUpdate,
    PlaceIn,
    PlaceUpdate,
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
        return user.role in ORG_ROLES
    return bool(place.organization_id == user.organization_id)


async def create_place(session: AsyncSession, user: User, data: PlaceIn) -> Place:
    if not _can_manage(user):
        raise PlaceError("Bu işlem için yetki yok.", 403)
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
                PlaceEntrance.place_id == place_id, PlaceEntrance.deleted_at.is_(None)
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
                AccessFeature.place_id == place_id, AccessFeature.deleted_at.is_(None)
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
