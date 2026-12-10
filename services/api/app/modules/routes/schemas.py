from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class RouteCreate(BaseModel):
    origin_latitude: float = Field(ge=-90, le=90)
    origin_longitude: float = Field(ge=-180, le=180)
    destination_latitude: float = Field(ge=-90, le=90)
    destination_longitude: float = Field(ge=-180, le=180)
    profile: list[str] = Field(default_factory=list)


class RouteStepOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    step_order: int
    instruction: str
    distance_m: float | None
    duration_s: int | None
    place_id: uuid.UUID | None
    entrance_id: uuid.UUID | None
    accessibility_note: str | None


class RouteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID | None
    origin_latitude: float
    origin_longitude: float
    destination_latitude: float
    destination_longitude: float
    profile_snapshot: dict[str, Any] | None
    status: str
    parent_route_id: uuid.UUID | None
    variant: str | None
    steps: list[RouteStepOut]
    created_at: datetime


class RouteListOut(BaseModel):
    items: list[RouteOut]


class RouteOption(BaseModel):
    variant: str
    steps: list[RouteStepOut]
    distance_m: float | None
    duration_s: int | None
    data_status: str


class RouteOptionsOut(BaseModel):
    options: list[RouteOption]


class FeedbackIn(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: str | None = Field(default=None, max_length=1000)


class RouteReplanIn(BaseModel):
    avoid_place_ids: list[uuid.UUID] = Field(default_factory=list)
