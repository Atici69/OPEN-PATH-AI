from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

CATEGORY_VALUES = (
    "hospital",
    "restaurant",
    "hotel",
    "public_building",
    "transport",
    "education",
    "other",
)


class PlaceIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    category: str = Field(default="other", min_length=1, max_length=64)
    address: str | None = Field(default=None, max_length=500)
    city: str | None = Field(default=None, max_length=120)
    country_code: str | None = Field(default=None, min_length=2, max_length=2)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    website: str | None = Field(default=None, max_length=500)
    phone: str | None = Field(default=None, max_length=40)
    organization_id: uuid.UUID | None = None


class PlaceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    category: str | None = Field(default=None, min_length=1, max_length=64)
    address: str | None = Field(default=None, max_length=500)
    city: str | None = Field(default=None, max_length=120)
    country_code: str | None = Field(default=None, min_length=2, max_length=2)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    website: str | None = Field(default=None, max_length=500)
    phone: str | None = Field(default=None, max_length=40)
    is_active: bool | None = None


class PlaceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID | None
    name: str
    description: str | None
    category: str
    address: str | None
    city: str | None
    country_code: str | None
    latitude: float | None
    longitude: float | None
    website: str | None
    phone: str | None
    is_active: bool


class PlaceListOut(BaseModel):
    items: list[PlaceOut]
    total: int


# --- Girişler (entrances) ---

class EntranceIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    is_public: bool = True


class EntranceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    is_public: bool | None = None
    is_active: bool | None = None


class EntranceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    place_id: uuid.UUID
    name: str
    description: str | None
    latitude: float | None
    longitude: float | None
    is_public: bool
    is_active: bool


# --- Erişim özellikleri (features) ---

FEATURE_TYPES = (
    "ramp",
    "elevator",
    "stairs",
    "door",
    "toilet",
    "parking",
    "tactile_path",
    "hearing_support",
)

ACCESS_STATUSES = (
    "unknown",
    "accessible",
    "partially_accessible",
    "inaccessible",
    "temporarily_closed",
    "under_reconstruction",
    "pending_verification",
    "conflicting",
)


class FeatureIn(BaseModel):
    entrance_id: uuid.UUID | None = None
    feature_type: str = Field(min_length=1, max_length=64)
    status: str = Field(default="unknown", min_length=1, max_length=32)

    @field_validator("feature_type")
    @classmethod
    def known_feature_type(cls, value: str) -> str:
        if value not in FEATURE_TYPES:
            raise ValueError(f"Bilinmeyen özellik türü: {value}")
        return value

    @field_validator("status")
    @classmethod
    def known_status(cls, value: str) -> str:
        if value not in ACCESS_STATUSES:
            raise ValueError(f"Bilinmeyen durum: {value}")
        return value
    description: str | None = Field(default=None, max_length=1000)
    measurements: dict[str, Any] | None = None


class FeatureUpdate(BaseModel):
    entrance_id: uuid.UUID | None = None
    feature_type: str | None = Field(default=None, min_length=1, max_length=64)
    status: str | None = Field(default=None, min_length=1, max_length=32)

    @field_validator("feature_type")
    @classmethod
    def known_feature_type(cls, value: str | None) -> str | None:
        if value is not None and value not in FEATURE_TYPES:
            raise ValueError(f"Bilinmeyen özellik türü: {value}")
        return value

    @field_validator("status")
    @classmethod
    def known_status(cls, value: str | None) -> str | None:
        if value is not None and value not in ACCESS_STATUSES:
            raise ValueError(f"Bilinmeyen durum: {value}")
        return value
    description: str | None = Field(default=None, max_length=1000)
    measurements: dict[str, Any] | None = None
    is_active: bool | None = None


class FeatureOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    place_id: uuid.UUID
    entrance_id: uuid.UUID | None
    feature_type: str
    status: str
    description: str | None
    measurements: dict[str, Any] | None
    is_active: bool


# --- Kanıt (evidence) ---

EVIDENCE_SOURCES = (
    "official",
    "provider",
    "user_report",
    "photo",
    "inspection",
    "imported",
)

VERIFICATION_STATUSES = ("pending", "verified", "rejected", "outdated")


class EvidenceIn(BaseModel):
    entrance_id: uuid.UUID | None = None
    feature_id: uuid.UUID | None = None
    source_type: str = Field(min_length=1, max_length=32)
    source_reference: str | None = Field(default=None, max_length=500)
    description: str | None = Field(default=None, max_length=2000)
    observed_at: datetime | None = None
    expires_at: datetime | None = None

    @field_validator("source_type")
    @classmethod
    def known_source(cls, value: str) -> str:
        if value not in EVIDENCE_SOURCES:
            raise ValueError(f"Bilinmeyen kanıt kaynağı: {value}")
        return value


class EvidenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    place_id: uuid.UUID
    entrance_id: uuid.UUID | None
    feature_id: uuid.UUID | None
    source_type: str
    source_reference: str | None
    description: str | None
    submitted_by: uuid.UUID | None
    observed_at: Any
    created_at: Any
    expires_at: Any
    verification_status: str
    verified_by: uuid.UUID | None
    verified_at: Any


class VerifyIn(BaseModel):
    verification_status: str = Field(min_length=1, max_length=16)
    reason: str | None = Field(default=None, max_length=500)

    @field_validator("verification_status")
    @classmethod
    def known_status(cls, value: str) -> str:
        if value not in VERIFICATION_STATUSES:
            raise ValueError(f"Bilinmeyen doğrulama durumu: {value}")
        return value
