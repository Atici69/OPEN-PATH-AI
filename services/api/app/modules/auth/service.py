"""Kimlik doğrulama ve hesap iş kuralları. Router ince kalır."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models import (
    AccessProfile,
    AuditLog,
    AuthToken,
    RefreshToken,
    RevokedAccessToken,
    User,
    UserPreference,
)
from app.modules.auth import security

INVALID_CREDENTIALS = "E-posta veya parola hatalı."

EMAIL_TOKEN_HOURS = 24
RESET_TOKEN_HOURS = 1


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


async def _revoke_refresh_row(
    session: AsyncSession, row: RefreshToken, now: datetime
) -> None:
    row.revoked_at = now
    if (
        row.access_jti
        and row.access_expires_at is not None
        and security.as_utc(row.access_expires_at) > now
    ):
        session.add(
            RevokedAccessToken(
                jti=row.access_jti,
                user_id=row.user_id,
                expires_at=row.access_expires_at,
            )
        )


async def _revoke_active_sessions(
    session: AsyncSession, user_id: uuid.UUID, now: datetime
) -> None:
    rows = (
        await session.scalars(
            select(RefreshToken).where(
                RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None)
            )
        )
    ).all()
    for row in rows:
        await _revoke_refresh_row(session, row, now)
    await session.execute(
        delete(RevokedAccessToken).where(RevokedAccessToken.expires_at <= now)
    )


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


async def issue_tokens(
    session: AsyncSession,
    user: User,
    device_name: str | None = None,
    user_agent: str | None = None,
) -> tuple[str, str, int]:
    access_token, expires_in = security.create_access_token(str(user.id), user.role)
    access_claims = security.decode_access_token(access_token)
    access_jti = str(access_claims["jti"])
    access_expires_at = datetime.now(UTC) + timedelta(seconds=expires_in)
    raw_refresh = security.new_refresh_token()
    session.add(
        RefreshToken(
            user_id=user.id,
            token_hash=security.hash_refresh_token(raw_refresh),
            device_name=device_name,
            user_agent=user_agent[:255] if user_agent else None,
            expires_at=datetime.now(UTC) + timedelta(days=settings.refresh_token_days),
            access_jti=access_jti,
            access_expires_at=access_expires_at,
        )
    )
    await session.commit()
    return access_token, raw_refresh, expires_in


async def rotate_refresh_token(session: AsyncSession, raw_token: str) -> tuple[str, str, int]:
    token_hash = security.hash_refresh_token(raw_token)
    stored = await session.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))

    now = datetime.now(UTC)
    if stored is None:
        raise AuthError("Yenileme belirteci geçersiz.", status_code=401)

    user_id = stored.user_id
    stored_id = stored.id
    device_name = stored.device_name
    user_agent = stored.user_agent

    if stored.revoked_at is not None:
        # Reuse of a rotated token signals possible theft. There is no token
        # family column yet, so revoke every active session for this account.
        await _revoke_active_sessions(session, user_id, now)
        await _audit(session, "auth.refresh_reuse_detected", user_id)
        await session.commit()
        raise AuthError(
            "Yenileme belirteci yeniden kullanılmış; oturumlar kapatıldı.", status_code=401
        )

    if security.as_utc(stored.expires_at) <= now:
        raise AuthError("Yenileme belirtecinin süresi dolmuş.", status_code=401)

    user = await session.get(User, user_id)
    if user is None or user.deleted_at is not None or not user.is_active:
        raise AuthError("Yenileme belirteci geçersiz.", status_code=401)

    # Conditional UPDATE makes rotation single-use under concurrent requests.
    result = await session.execute(
        update(RefreshToken)
        .where(
            RefreshToken.id == stored_id,
            RefreshToken.revoked_at.is_(None),
            RefreshToken.expires_at > now,
        )
        .values(revoked_at=now, last_used_at=now)
        .execution_options(synchronize_session=False)
    )
    if result.rowcount != 1:
        await session.rollback()
        await _revoke_active_sessions(session, user_id, now)
        await _audit(session, "auth.refresh_reuse_detected", user_id)
        await session.commit()
        raise AuthError(
            "Yenileme belirteci yeniden kullanılmış; oturumlar kapatıldı.", status_code=401
        )

    if (
        stored.access_jti
        and stored.access_expires_at is not None
        and security.as_utc(stored.access_expires_at) > now
    ):
        session.add(
            RevokedAccessToken(
                jti=stored.access_jti,
                user_id=user_id,
                expires_at=stored.access_expires_at,
            )
        )
    access_token, expires_in = security.create_access_token(str(user.id), user.role)
    access_claims = security.decode_access_token(access_token)
    access_jti = str(access_claims["jti"])
    access_expires_at = now + timedelta(seconds=expires_in)
    raw_refresh = security.new_refresh_token()
    session.add(
        RefreshToken(
            user_id=user.id,
            token_hash=security.hash_refresh_token(raw_refresh),
            device_name=device_name,
            user_agent=user_agent[:255] if user_agent else None,
            expires_at=now + timedelta(days=settings.refresh_token_days),
            access_jti=access_jti,
            access_expires_at=access_expires_at,
        )
    )
    await session.commit()
    return access_token, raw_refresh, expires_in


async def revoke_refresh_token(session: AsyncSession, raw_token: str) -> None:
    token_hash = security.hash_refresh_token(raw_token)
    stored = await session.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
    if stored is None or stored.revoked_at is not None:
        return
    await _revoke_refresh_row(session, stored, datetime.now(UTC))
    await session.commit()


async def _issue_auth_token(session: AsyncSession, user: User, kind: str, hours: int) -> str:
    raw = security.new_opaque_token()
    session.add(
        AuthToken(
            user_id=user.id,
            kind=kind,
            token_hash=security.hash_token(raw),
            expires_at=datetime.now(UTC) + timedelta(hours=hours),
        )
    )
    await session.commit()
    return raw


async def _consume_auth_token(session: AsyncSession, raw_token: str, kind: str) -> AuthToken:
    stored = await session.scalar(
        select(AuthToken).where(
            AuthToken.token_hash == security.hash_token(raw_token), AuthToken.kind == kind
        )
    )
    now = datetime.now(UTC)
    if stored is None or stored.used_at is not None:
        raise AuthError("Belirteç geçersiz veya daha önce kullanılmış.", status_code=400)
    if security.as_utc(stored.expires_at) <= now:
        raise AuthError("Belirtecin süresi dolmuş.", status_code=400)
    stored.used_at = now
    return stored


async def request_email_verification(session: AsyncSession, user: User) -> str:
    if user.email_verified_at is not None:
        raise AuthError("E-posta zaten doğrulanmış.", status_code=409)
    raw = await _issue_auth_token(session, user, "email_verify", EMAIL_TOKEN_HOURS)
    await _audit(session, "auth.email_verification_requested", user.id)
    await session.commit()
    return raw


async def confirm_email_verification(session: AsyncSession, raw_token: str) -> None:
    stored = await _consume_auth_token(session, raw_token, "email_verify")
    user = await session.get(User, stored.user_id)
    if user is None or user.deleted_at is not None:
        raise AuthError("Belirteç geçersiz.", status_code=400)
    user.email_verified_at = datetime.now(UTC)
    await _audit(session, "auth.email_verified", user.id)
    await session.commit()


async def request_password_reset(session: AsyncSession, email: str) -> str | None:
    normalized = email.strip().lower()
    user = await session.scalar(
        select(User).where(User.email == normalized, User.deleted_at.is_(None))
    )
    if user is None or not user.is_active:
        # Kullanıcı yoklamasını engellemek için yine de başarılı yanıt verilir.
        return None
    raw = await _issue_auth_token(session, user, "password_reset", RESET_TOKEN_HOURS)
    await _audit(session, "auth.password_reset_requested", user.id)
    await session.commit()
    return raw


async def reset_password(session: AsyncSession, raw_token: str, new_password: str) -> None:
    stored = await _consume_auth_token(session, raw_token, "password_reset")
    user = await session.get(User, stored.user_id)
    if user is None or user.deleted_at is not None or not user.is_active:
        raise AuthError("Belirteç geçersiz.", status_code=400)

    now = datetime.now(UTC)
    user.password_hash = security.hash_password(new_password)
    user.failed_login_count = 0
    user.locked_until = None
    await _revoke_active_sessions(session, user.id, now)
    await _audit(session, "auth.password_reset", user.id)
    await session.commit()


async def list_sessions(session: AsyncSession, user: User) -> list[RefreshToken]:
    now = datetime.now(UTC)
    rows = (
        await session.scalars(
            select(RefreshToken)
            .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
            .order_by(RefreshToken.created_at.desc())
        )
    ).all()
    return [item for item in rows if security.as_utc(item.expires_at) > now]


async def revoke_session(session: AsyncSession, user: User, session_id: str) -> None:
    try:
        parsed_id = uuid.UUID(session_id)
    except ValueError as error:
        raise AuthError("Oturum bulunamadı.", status_code=404) from error

    stored = await session.get(RefreshToken, parsed_id)
    if stored is None or stored.user_id != user.id:
        raise AuthError("Oturum bulunamadı.", status_code=404)
    if stored.revoked_at is None:
        now = datetime.now(UTC)
        await _revoke_refresh_row(session, stored, now)
        await _audit(session, "auth.session_revoked", user.id, session_id=str(stored.id))
        await session.commit()


async def delete_account(session: AsyncSession, user: User) -> None:
    now = datetime.now(UTC)
    user.deleted_at = now
    user.is_active = False
    # E-posta adresini serbest bırak; kişisel veri tutma.
    user.email = f"deleted+{user.id}@invalid.local"
    await _revoke_active_sessions(session, user.id, now)
    await _audit(session, "account.deleted", user.id)
    await session.commit()


async def export_account(session: AsyncSession, user: User) -> dict[str, Any]:
    profile = await session.scalar(
        select(AccessProfile).where(
            AccessProfile.user_id == user.id, AccessProfile.deleted_at.is_(None)
        )
    )
    preferences = await session.scalar(
        select(UserPreference).where(UserPreference.user_id == user.id)
    )
    sessions = (
        await session.scalars(
            select(RefreshToken)
            .where(RefreshToken.user_id == user.id)
            .order_by(RefreshToken.created_at.desc())
        )
    ).all()
    events = (
        await session.scalars(
            select(AuditLog)
            .where(AuditLog.actor_id == user.id)
            .order_by(AuditLog.created_at.desc())
            .limit(100)
        )
    ).all()

    return {
        "exported_at": datetime.now(UTC),
        "user": {
            "id": str(user.id),
            "email": user.email,
            "role": user.role,
            "email_verified": user.email_verified,
            "created_at": user.created_at,
        },
        "access_profile": None
        if profile is None
        else {"name": profile.name, "needs": profile.needs, "notes": profile.notes},
        "preferences": None
        if preferences is None
        else {"locale": preferences.locale, "settings": preferences.settings},
        "sessions": [
            {
                "id": str(item.id),
                "device_name": item.device_name,
                "created_at": item.created_at,
                "expires_at": item.expires_at,
                "revoked": item.revoked_at is not None,
            }
            for item in sessions
        ],
        "security_events": [
            {"action": item.action, "at": item.created_at, "meta": item.meta} for item in events
        ],
    }
