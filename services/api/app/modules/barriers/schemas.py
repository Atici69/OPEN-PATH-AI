from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

BARRIER_TYPES = {
    "stairs",
    "broken_elevator",
    "broken_ramp",
    "closed_entrance",
    "construction",
    "temporary_closure",
    "other",
}


class BarrierCreateIn(BaseModel):
    barrier_type: str = Field(..., min_length=2, max_length=32)
    description: str | None = Field(default=None, max_length=1000)
    severity: str = Field(default="medium", pattern="^(low|medium|high)$")
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    place_id: uuid.UUID | None = None
    entrance_id: uuid.UUID | None = None
    expected_resolution_at: datetime | None = None


class BarrierResolveIn(BaseModel):
    status: str = Field(default="resolved", pattern="^(resolved|rejected)$")
    note: str | None = Field(default=None, max_length=500)


class BarrierOut(BaseModel):
    id: uuid.UUID
    reporter_id: uuid.UUID | None = None
    place_id: uuid.UUID | None = None
    entrance_id: uuid.UUID | None = None
    latitude: float | None = None
    longitude: float | None = None
    barrier_type: str
    description: str | None = None
    severity: str
    status: str
    expected_resolution_at: datetime | None = None
    resolved_at: datetime | None = None
    resolved_by: uuid.UUID | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
