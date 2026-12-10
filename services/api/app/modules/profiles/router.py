"""Erişilebilirlik profili uçları."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.modules.auth.deps import CurrentUser
from app.modules.profiles import service
from app.modules.profiles.catalog import CATALOG
from app.modules.profiles.schemas import (
    NeedItem,
    PreferencesIn,
    PreferencesOut,
    ProfileIn,
    ProfileOut,
)

router = APIRouter(prefix="/me", tags=["profile"])
catalog_router = APIRouter(tags=["profile"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]


@router.get("/profile", response_model=ProfileOut)
async def read_profile(user: CurrentUser, session: SessionDep) -> ProfileOut:
    profile = await service.get_or_create_profile(session, user)
    return ProfileOut.model_validate(profile)


@router.put("/profile", response_model=ProfileOut)
async def update_profile(payload: ProfileIn, user: CurrentUser, session: SessionDep) -> ProfileOut:
    profile = await service.save_profile(session, user, payload)
    return ProfileOut.model_validate(profile)


@router.get("/preferences", response_model=PreferencesOut)
async def read_preferences(user: CurrentUser, session: SessionDep) -> PreferencesOut:
    preferences = await service.get_or_create_preferences(session, user)
    return PreferencesOut.model_validate(preferences)


@router.put("/preferences", response_model=PreferencesOut)
async def update_preferences(
    payload: PreferencesIn, user: CurrentUser, session: SessionDep
) -> PreferencesOut:
    preferences = await service.save_preferences(session, user, payload)
    return PreferencesOut.model_validate(preferences)


@catalog_router.get("/access-needs", response_model=list[NeedItem])
async def list_access_needs() -> list[NeedItem]:
    """Desteklenen ihtiyaç kodları. Kimlik gerekmez."""
    return [NeedItem(**item) for item in CATALOG]
