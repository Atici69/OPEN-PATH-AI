"""Parola ve belirteç güvenliği."""

from __future__ import annotations

import hashlib
import secrets
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

from app.core.config import settings

_hasher = PasswordHasher()  # Varsayılan: Argon2id

# Bilinmeyen e-postada da parola doğrulaması yapmak için sabit bir sahte hash.
_DUMMY_HASH = _hasher.hash("dummy-password-for-timing")

ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def burn_time() -> None:
    """Kullanıcı bulunamadığında yanıt süresini eşitle."""
    verify_password(_DUMMY_HASH, "wrong-password")


def create_access_token(subject: str, role: str) -> tuple[str, int]:
    """Kısa ömürlü erişim belirteci üret. (token, saniye) döner."""
    now = datetime.now(UTC)
    expires_in = settings.access_token_minutes * 60
    payload = {
        "sub": subject,
        "role": role,
        "type": "access",
        "iat": now,
        "exp": now + timedelta(seconds=expires_in),
        "jti": secrets.token_urlsafe(16),
    }
    encoded: str | bytes = jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM)
    token = encoded.decode("utf-8") if isinstance(encoded, bytes) else encoded
    return token, expires_in


def decode_access_token(token: str) -> dict[str, object]:
    """Geçersiz veya süresi geçmiş belirteçte jwt.PyJWTError fırlatır."""
    payload: dict[str, object] = jwt.decode(
        token, settings.secret_key, algorithms=[ALGORITHM], options={"require": ["exp", "sub"]}
    )
    if payload.get("type") != "access":
        raise jwt.InvalidTokenError("Belirteç türü erişim değil.")
    return payload


def new_refresh_token() -> str:
    """Yenileme belirteci: opak, tahmin edilemez."""
    return secrets.token_urlsafe(48)


def new_opaque_token() -> str:
    """E-posta doğrulama ve parola sıfırlama belirteci."""
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """Veritabanında yalnızca özet tutulur."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def hash_refresh_token(token: str) -> str:
    return hash_token(token)


def as_utc(value: datetime) -> datetime:
    """SQLite saat dilimi bilgisini saklamaz; karşılaştırma için düzelt."""
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)
