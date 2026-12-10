"""Sağlık uçları. Canlılık ve hazırlık ayrıdır."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    status: Literal["ok"]
    service: str = "open-path-api"
    version: str = "0.1.0"


class ReadyResponse(BaseModel):
    status: Literal["ok", "degraded"]
    database: Literal["ok", "unavailable"]


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Süreç ayakta mı? Veritabanına bakmaz."""
    return HealthResponse(status="ok")


@router.get("/health/ready", response_model=ReadyResponse)
async def ready(session: Annotated[AsyncSession, Depends(get_session)]) -> ReadyResponse:
    """İstek almaya hazır mı? Veritabanını dener."""
    try:
        await session.execute(text("SELECT 1"))
    except Exception:
        return ReadyResponse(status="degraded", database="unavailable")
    return ReadyResponse(status="ok", database="ok")
