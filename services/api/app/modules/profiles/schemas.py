"""Erişilebilirlik profili ve tercihler için şemalar."""

from __future__ import annotations

import uuid
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.modules.profiles.catalog import NEED_CODES

Locale = Literal["tr", "en", "ar"]


class NeedItem(BaseModel):
    code: str
    group: str
    label_tr: str
    label_en: str


class ProfileIn(BaseModel):
    name: str = Field(default="Profilim", min_length=1, max_length=80)
    needs: list[str] = Field(default_factory=list, max_length=20)
    notes: str | None = Field(default=None, max_length=1000)

    @field_validator("needs")
    @classmethod
    def known_codes_only(cls, value: list[str]) -> list[str]:
        unknown = sorted(set(value) - NEED_CODES)
        if unknown:
            raise ValueError(f"Bilinmeyen ihtiyaç kodu: {', '.join(unknown)}")
        # Sıra korunur, tekrar silinir.
        return list(dict.fromkeys(value))


class ProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    needs: list[str]
    notes: str | None


class PreferencesIn(BaseModel):
    locale: Locale = "tr"
    settings: dict[str, Any] = Field(default_factory=dict)


class PreferencesOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    locale: str
    settings: dict[str, Any]


class SessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    device_name: str | None
    user_agent: str | None
    created_at: Any
    expires_at: Any
