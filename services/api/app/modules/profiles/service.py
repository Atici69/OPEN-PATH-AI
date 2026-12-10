"""Erişilebilirlik profili ve tercih iş kuralları."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AccessProfile, User, UserPreference
from app.modules.profiles.schemas import PreferencesIn, ProfileIn


async def get_or_create_profile(session: AsyncSession, user: User) -> AccessProfile:
    profile = await session.scalar(
        select(AccessProfile)
        .where(AccessProfile.user_id == user.id, AccessProfile.deleted_at.is_(None))
        .order_by(AccessProfile.created_at)
        .limit(1)
    )
    if profile is not None:
        return profile
    profile = AccessProfile(user_id=user.id, name="Profilim", needs=[], notes=None)
    session.add(profile)
    await session.commit()
    await session.refresh(profile)
    return profile


async def save_profile(session: AsyncSession, user: User, data: ProfileIn) -> AccessProfile:
    profile = await get_or_create_profile(session, user)
    profile.name = data.name
    profile.needs = data.needs
    profile.notes = data.notes
    await session.commit()
    await session.refresh(profile)
    return profile


async def get_or_create_preferences(session: AsyncSession, user: User) -> UserPreference:
    preferences = await session.scalar(
        select(UserPreference).where(UserPreference.user_id == user.id)
    )
    if preferences is not None:
        return preferences
    preferences = UserPreference(user_id=user.id, locale="tr", settings={})
    session.add(preferences)
    await session.commit()
    await session.refresh(preferences)
    return preferences


async def save_preferences(
    session: AsyncSession, user: User, data: PreferencesIn
) -> UserPreference:
    preferences = await get_or_create_preferences(session, user)
    preferences.locale = data.locale
    preferences.settings = data.settings
    await session.commit()
    await session.refresh(preferences)
    return preferences
