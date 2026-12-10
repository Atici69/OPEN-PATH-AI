"""Kimlik doğrulama iş kuralları. Router ince kalır."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models import AuditLog, RefreshToken, User
from app.modules.auth import security

INVALID_CREDENTIALS = "E-posta veya parola hatalı."


class AuthError(Exception):
    """Kimlik doğrulama hatası. Router bunu HTTP yanıtına çevirir."""

    def __init__(self, message: str, status_code: int, retry_after: int | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.retry_after = retry_after


async def _audit(
    session: AsyncSession, action: str, actor_id: uuid.UUID | None, **meta: object
) -> None:
    session.add(AuditLog(action=action, actor_id=actor_id, meta=dict(meta)))


async def register(session: AsyncSession, email: str, password: str) -> User:
    normalized = email.strip().lower()
    existing = await session.scalar(select(User).where(User.email == normalized))
    if existing is not None:
        raise AuthError("Bu e-posta zaten kayıtlı.", status_code=409)

    user = User(email=normalized, password_hash=security.hash_password(password), role="user")
    session.add(user)
    await session.flush()
    await _audit(session, "auth.register", user.id)
    await session.commit()
    return user


async def authenticate(session: AsyncSession, email: str, password: str) -> User:
    normalized = email.strip().lower()
    user = await session.scalar(
        select(User).where(User.email == normalized, User.deleted_at.is_(None))
    )

    if user is None or not user.is_active:
        security.burn_time()
        await _audit(session, "auth.login_failed", None, reason="unknown_user")
        await session.commit()
        raise AuthError(INVALID_CREDENTIALS, status_code=401)

    now = datetime.now(UTC)
    if user.locked_until is not None and security.as_utc(user.locked_until) > now:
        retry_after = int((security.as_utc(user.locked_until) - now).total_seconds())
        raise AuthError(
            "Hesap geçici olarak kilitli. Biraz sonra tekrar deneyin.",
            status_code=423,
            retry_after=max(retry_after, 1),
        )

    if not security.verify_password(user.password_hash, password):
        user.failed_login_count += 1
        if user.failed_login_count >= settings.max_failed_logins:
            user.locked_until = now + timedelta(minutes=settings.lockout_minutes)
            user.failed_login_count = 0
            await _audit(session, "auth.login_locked", user.id)
            await session.commit()
            raise AuthError(
                "Çok fazla hatalı deneme. Hesap geçici olarak kilitlendi.",
                status_code=423,
                retry_after=settings.lockout_minutes * 60,
            )
        await _audit(session, "auth.login_failed", user.id, attempt=user.failed_login_count)
        await session.commit()
        raise AuthError(INVALID_CREDENTIALS, status_code=401)

    user.failed_login_count = 0
    user.locked_until = None
    await _audit(session, "auth.login_success", user.id)
    await session.commit()
    return user


async def issue_tokens(session: AsyncSession, user: User) -> tuple[str, str, int]:
    access_token, expires_in = security.create_access_token(str(user.id), user.role)
    raw_refresh = security.new_refresh_token()
    session.add(
        RefreshToken(
            user_id=user.id,
            token_hash=security.hash_refresh_token(raw_refresh),
            expires_at=datetime.now(UTC) + timedelta(days=settings.refresh_token_days),
        )
    )
    await session.commit()
    return access_token, raw_refresh, expires_in


async def rotate_refresh_token(session: AsyncSession, raw_token: str) -> tuple[str, str, int]:
    token_hash = security.hash_refresh_token(raw_token)
    stored = await session.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))

    now = datetime.now(UTC)
    if stored is None or stored.revoked_at is not None:
        raise AuthError("Yenileme belirteci geçersiz.", status_code=401)
    if security.as_utc(stored.expires_at) <= now:
        raise AuthError("Yenileme belirtecinin süresi dolmuş.", status_code=401)

    user = await session.get(User, stored.user_id)
    if user is None or user.deleted_at is not None or not user.is_active:
        raise AuthError("Yenileme belirteci geçersiz.", status_code=401)

    stored.revoked_at = now
    await session.commit()
    return await issue_tokens(session, user)


async def revoke_refresh_token(session: AsyncSession, raw_token: str) -> None:
    token_hash = security.hash_refresh_token(raw_token)
    stored = await session.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
    if stored is None or stored.revoked_at is not None:
        return
    stored.revoked_at = datetime.now(UTC)
    await session.commit()
