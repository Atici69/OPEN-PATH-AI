"""Yönetici uçları. Yalnızca platform_admin erişir."""

from __future__ import annotations

import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.models import AuditLog, User
from app.modules.auth.deps import AdminUser

router = APIRouter(prefix="/admin", tags=["admin"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]

Role = Literal["user", "org_staff", "org_admin", "city_admin", "platform_admin"]


class AdminUserOut(BaseModel):
    id: uuid.UUID
    email: str
    role: str
    is_active: bool
    email_verified: bool


class RoleUpdate(BaseModel):
    role: Role


@router.get("/users", response_model=list[AdminUserOut])
async def list_users(
    admin: AdminUser,
    session: SessionDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[AdminUserOut]:
    users = (
        await session.scalars(
            select(User)
            .where(User.deleted_at.is_(None))
            .order_by(User.created_at)
            .limit(limit)
            .offset(offset)
        )
    ).all()
    return [
        AdminUserOut(
            id=item.id,
            email=item.email,
            role=item.role,
            is_active=item.is_active,
            email_verified=item.email_verified,
        )
        for item in users
    ]


@router.patch("/users/{user_id}/role", response_model=AdminUserOut)
async def change_role(
    user_id: uuid.UUID, payload: RoleUpdate, admin: AdminUser, session: SessionDep
) -> AdminUserOut:
    user = await session.get(User, user_id)
    if user is None or user.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kullanıcı bulunamadı.")

    user.role = payload.role
    session.add(
        AuditLog(
            actor_id=admin.id,
            action="admin.role_changed",
            target_type="user",
            target_id=str(user.id),
            meta={"role": payload.role},
        )
    )
    await session.commit()
    await session.refresh(user)
    return AdminUserOut(
        id=user.id,
        email=user.email,
        role=user.role,
        is_active=user.is_active,
        email_verified=user.email_verified,
    )
