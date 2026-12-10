from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class RouteCreateIn(BaseModel):
    origin_latitude: float = Field(..., ge=-90, le=90)
    origin_longitude: float = Field(..., ge=-180, le=180)
    destination_latitude: float = Field(..., ge=-90, le=90)
    destination_longitude: float = Field(..., ge=-180, le=180)
    needs: list[str] = Field(default_factory=list)


class RouteStepOut(BaseModel):
    id: uuid.UUID
    step_order: int
    instruction: str
    distance_m: float | None = None
    duration_s: int | None = None
    place_id: uuid.UUID | None = None
    entrance_id: uuid.UUID | None = None
    accessibility_note: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class RouteOut(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID | None = None
    origin_latitude: float
    origin_longitude: float
    destination_latitude: float
    destination_longitude: float
    profile_snapshot: dict[str, Any] | None = None
    status: str
    created_at: datetime
    updated_at: datetime
    steps: list[RouteStepOut] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class RouteFeedbackIn(BaseModel):
    rating: int = Field(..., ge=1, le=5)
    comment: str | None = Field(default=None, max_length=500)
