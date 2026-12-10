"""Kimlik doğrulama istek ve yanıt şemaları."""

from __future__ import annotations

import uuid
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


def check_password_strength(value: str) -> str:
    if len(value) < 10:
        raise ValueError("Parola en az 10 karakter olmalı.")
    if not any(c.isalpha() for c in value) or not any(c.isdigit() for c in value):
        raise ValueError("Parola en az bir harf ve bir rakam içermeli.")
    return value


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128, description="En az 10 karakter")

    @field_validator("password")
    @classmethod
    def password_needs_letter_and_digit(cls, value: str) -> str:
        return check_password_strength(value)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    role: str
    email_verified: bool


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"  # noqa: S105 — parola değil, şema alanı
    expires_in: int = Field(description="Erişim belirtecinin ömrü, saniye")


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=20, max_length=200)


class MessageOut(BaseModel):
    message: str


class TokenConfirmRequest(BaseModel):
    token: str = Field(min_length=10, max_length=200)


class PasswordForgotRequest(BaseModel):
    email: EmailStr


class PasswordResetRequest(BaseModel):
    token: str = Field(min_length=10, max_length=200)
    new_password: str = Field(min_length=10, max_length=128)

    @field_validator("new_password")
    @classmethod
    def password_needs_letter_and_digit(cls, value: str) -> str:
        return check_password_strength(value)


class TokenDeliveryOut(BaseModel):
    """Belirteç nasıl iletildi? Demo modunda belirteç yanıtta döner."""

    delivery: Literal["email", "demo", "not_configured"]
    message: str
    debug_token: str | None = None
