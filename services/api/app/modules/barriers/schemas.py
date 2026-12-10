from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

BARRIER_TYPES = (
    "stairs",
    "broken_elevator",
    "broken_ramp",
    "closed_entrance",
    "construction",
    "temporary_closure",
    "other",
)

SEVERITIES = ("low", "medium", "high")
STATUSES = ("active", "resolved", "expired", "rejected")


class BarrierCreate(BaseModel):
    place_id: uuid.UUID | None = None
    entrance_id: uuid.UUID | None = None
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    barrier_type: str = Field(min_length=1, max_length=32)
    description: str | None = Field(default=None, max_length=1000)
    severity: str = Field(default="medium", min_length=1, max_length=16)
    expected_resolution_at: datetime | None = None

    @classmethod
    def _validate(cls, value: str, allowed: tuple[str, ...], label: str) -> str:
        if value not in allowed:
            raise ValueError(f"Bilinmeyen {label}: {value}")
        return value


class BarrierResolve(BaseModel):
    status: str = Field(default="resolved", min_length=1, max_length=16)
    note: str | None = Field(default=None, max_length=500)


class BarrierOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    reporter_id: uuid.UUID | None
    place_id: uuid.UUID | None
    entrance_id: uuid.UUID | None
    latitude: float | None
    longitude: float | None
    barrier_type: str
    description: str | None
    severity: str
    status: str
    expected_resolution_at: datetime | None
    resolved_at: datetime | None
    resolved_by: uuid.UUID | None
    created_at: datetime


class BarrierListOut(BaseModel):
    items: list[BarrierOut]
