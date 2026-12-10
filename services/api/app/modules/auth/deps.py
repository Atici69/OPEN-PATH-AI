"""Kimlik doğrulama bağımlılıkları: geçerli kullanıcı ve rol kontrolü."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.models import RevokedAccessToken, User
from app.modules.auth.security import decode_access_token

bearer_scheme = HTTPBearer(auto_error=False)

UNAUTHORIZED = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Giriş gerekli.",
    headers={"WWW-Authenticate": "Bearer"},
)


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> User:
    if credentials is None:
        raise UNAUTHORIZED
    try:
        payload = decode_access_token(credentials.credentials)
    except jwt.PyJWTError as error:
        raise UNAUTHORIZED from error

    raw_id = payload.get("sub")
    jti = payload.get("jti")
    if not isinstance(raw_id, str) or not isinstance(jti, str):
        raise UNAUTHORIZED
    revoked = await session.scalar(
        select(RevokedAccessToken).where(
            RevokedAccessToken.jti == jti,
            RevokedAccessToken.expires_at > datetime.now(UTC),
        )
    )
    if revoked is not None:
        raise UNAUTHORIZED
    try:
        user_id = uuid.UUID(raw_id)
    except ValueError as error:
        raise UNAUTHORIZED from error

    user = await session.get(User, user_id)
    if user is None or user.deleted_at is not None or not user.is_active:
        raise UNAUTHORIZED
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


async def get_admin_user(user: CurrentUser) -> User:
    if user.role != "platform_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Bu işlem için yetki yok."
        )
    return user


AdminUser = Annotated[User, Depends(get_admin_user)]
