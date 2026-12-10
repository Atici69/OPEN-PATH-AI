"""Kurum yaşam döngüsü ve kurum içi üyelik yönetimi."""

from __future__ import annotations

import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.models import AuditLog, User
from app.models.places import Organization
from app.modules.auth.deps import AdminUser, CurrentUser
from app.modules.auth.schemas import MessageOut

router = APIRouter(prefix="/organizations", tags=["organizations"])
admin_router = APIRouter(prefix="/admin/organizations", tags=["admin", "organizations"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]


class OrganizationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    slug: str = Field(min_length=3, max_length=80, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    admin_email: EmailStr


class OrganizationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    slug: str


class OrganizationMemberAdd(BaseModel):
    email: EmailStr


class OrganizationMemberOut(BaseModel):
    id: uuid.UUID
    email: str
    role: Literal["org_admin", "org_staff"]
    is_active: bool


def _require_org_admin(user: User) -> uuid.UUID:
    if user.role != "org_admin" or user.organization_id is None:
        raise HTTPException(status_code=403, detail="Kurum yöneticisi yetkisi gerekli.")
    return user.organization_id


async def _active_organization(session: AsyncSession, org_id: uuid.UUID) -> Organization:
    organization = await session.scalar(
        select(Organization).where(
            Organization.id == org_id,
            Organization.deleted_at.is_(None),
        )
    )
    if organization is None:
        raise HTTPException(status_code=404, detail="Kurum bulunamadı.")
    return organization


@admin_router.get("", response_model=list[OrganizationOut])
async def list_organizations(
    admin: AdminUser, session: SessionDep
) -> list[OrganizationOut]:
    organizations = (
        await session.scalars(
            select(Organization)
            .where(Organization.deleted_at.is_(None))
            .order_by(Organization.name)
            .limit(200)
        )
    ).all()
    return [OrganizationOut.model_validate(item) for item in organizations]


@admin_router.post("", response_model=OrganizationOut, status_code=status.HTTP_201_CREATED)
async def create_organization(
    payload: OrganizationCreate, admin: AdminUser, session: SessionDep
) -> OrganizationOut:
    email = str(payload.admin_email).lower()
    owner = await session.scalar(select(User).where(User.email == email))
    if owner is None or owner.deleted_at is not None or not owner.is_active:
        raise HTTPException(
            status_code=404,
            detail="Kurum yöneticisi olarak atanacak aktif kullanıcı bulunamadı.",
        )
    if owner.organization_id is not None or owner.role not in {"user", "org_staff"}:
        raise HTTPException(
            status_code=409,
            detail="Kullanıcı zaten bir kuruma bağlı veya kurum yöneticisi olamaz.",
        )
    organization = Organization(name=payload.name.strip(), slug=payload.slug)
    session.add(organization)
    try:
        await session.flush()
        owner.organization_id = organization.id
        owner.role = "org_admin"
        session.add(
            AuditLog(
                actor_id=admin.id,
                action="organization.created",
                target_type="organization",
                target_id=str(organization.id),
                meta={"slug": organization.slug, "initial_admin_id": str(owner.id)},
            )
        )
        await session.commit()
    except IntegrityError as error:
        await session.rollback()
        raise HTTPException(
            status_code=409, detail="Bu kurum kısa adı zaten kullanılıyor."
        ) from error
    await session.refresh(organization)
    return OrganizationOut.model_validate(organization)


@router.get("/me", response_model=OrganizationOut)
async def read_my_organization(user: CurrentUser, session: SessionDep) -> OrganizationOut:
    if user.role not in {"org_admin", "org_staff"} or user.organization_id is None:
        raise HTTPException(status_code=403, detail="Bir kurum üyeliğiniz bulunmuyor.")
    organization = await _active_organization(session, user.organization_id)
    return OrganizationOut.model_validate(organization)


@router.get("/me/members", response_model=list[OrganizationMemberOut])
async def list_my_organization_members(
    user: CurrentUser, session: SessionDep
) -> list[OrganizationMemberOut]:
    if user.role not in {"org_admin", "org_staff"} or user.organization_id is None:
        raise HTTPException(status_code=403, detail="Bir kurum üyeliğiniz bulunmuyor.")
    await _active_organization(session, user.organization_id)
    members = (
        await session.scalars(
            select(User)
            .where(
                User.organization_id == user.organization_id,
                User.deleted_at.is_(None),
            )
            .order_by(User.email)
            .limit(500)
        )
    ).all()
    return [
        OrganizationMemberOut(
            id=member.id,
            email=member.email,
            role=member.role,
            is_active=member.is_active,
        )
        for member in members
        if member.role in {"org_admin", "org_staff"}
    ]


@router.post(
    "/me/members",
    response_model=OrganizationMemberOut,
    status_code=status.HTTP_201_CREATED,
)
async def add_organization_member(
    payload: OrganizationMemberAdd, user: CurrentUser, session: SessionDep
) -> OrganizationMemberOut:
    org_id = _require_org_admin(user)
    await _active_organization(session, org_id)
    email = str(payload.email).lower()
    member = await session.scalar(select(User).where(User.email == email))
    if member is None or member.deleted_at is not None or not member.is_active:
        raise HTTPException(status_code=404, detail="Aktif kullanıcı bulunamadı.")
    if member.id == user.id:
        raise HTTPException(status_code=409, detail="Kendinizi yeniden üye ekleyemezsiniz.")
    if member.organization_id is not None and member.organization_id != org_id:
        raise HTTPException(status_code=409, detail="Kullanıcı başka bir kuruma bağlı.")
    if member.role not in {"user", "org_staff"}:
        raise HTTPException(
            status_code=409,
            detail="Bu kullanıcı rolü kurum üyeliği için uygun değil.",
        )
    member.organization_id = org_id
    member.role = "org_staff"
    session.add(
        AuditLog(
            actor_id=user.id,
            action="organization.member_added",
            target_type="user",
            target_id=str(member.id),
            meta={"organization_id": str(org_id), "role": "org_staff"},
        )
    )
    await session.commit()
    await session.refresh(member)
    return OrganizationMemberOut(
        id=member.id,
        email=member.email,
        role="org_staff",
        is_active=member.is_active,
    )


@router.delete("/me/members/{member_id}", response_model=MessageOut)
async def remove_organization_member(
    member_id: uuid.UUID, user: CurrentUser, session: SessionDep
) -> MessageOut:
    org_id = _require_org_admin(user)
    if member_id == user.id:
        raise HTTPException(status_code=409, detail="Kurum yöneticisi kendisini çıkaramaz.")
    member = await session.scalar(
        select(User).where(
            User.id == member_id,
            User.organization_id == org_id,
            User.deleted_at.is_(None),
        )
    )
    if member is None or member.role != "org_staff":
        raise HTTPException(status_code=404, detail="Kurum personeli bulunamadı.")
    member.organization_id = None
    member.role = "user"
    session.add(
        AuditLog(
            actor_id=user.id,
            action="organization.member_removed",
            target_type="user",
            target_id=str(member.id),
            meta={"organization_id": str(org_id)},
        )
    )
    await session.commit()
    return MessageOut(message="Kurum personeli çıkarıldı.")
