"""FastAPI uygulaması."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.health import router as health_router
from app.core.config import settings
from app.core.db import engine
from app.modules.admin.router import router as admin_router
from app.modules.auth.router import router as auth_router
from app.modules.barriers.router import router as barriers_router
from app.modules.me.router import router as me_router
from app.modules.places.router import router as places_router
from app.modules.profiles.router import catalog_router
from app.modules.profiles.router import router as profiles_router
from app.modules.routes.router import router as routes_router


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    settings.check_production_safety()
    yield
    await engine.dispose()


def create_app() -> FastAPI:
    app = FastAPI(
        title="OPEN PATH AI API",
        version="0.3.0",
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
    app.include_router(auth_router, prefix=settings.api_prefix)
    app.include_router(profiles_router, prefix=settings.api_prefix)
    app.include_router(me_router, prefix=settings.api_prefix)
    app.include_router(places_router, prefix=settings.api_prefix)
    app.include_router(barriers_router, prefix=settings.api_prefix)
    app.include_router(routes_router, prefix=settings.api_prefix)
    app.include_router(admin_router, prefix=settings.api_prefix)
    app.include_router(catalog_router, prefix=settings.api_prefix)
    return app


app = create_app()
