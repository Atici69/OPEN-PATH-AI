"""FastAPI uygulaması."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.health import router as health_router
from app.core.config import settings
from app.core.db import engine


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    settings.check_production_safety()
    yield
    await engine.dispose()


def create_app() -> FastAPI:
    app = FastAPI(
        title="OPEN PATH AI API",
        version="0.1.0",
        description="Erişilebilir yaşam ve hareketlilik platformu.",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["*"],
    )
    app.include_router(health_router)
    return app


app = create_app()
