"""FastAPI uygulaması."""

# ruff: noqa: I001

from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from time import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from redis.asyncio import Redis

from app.api.health import router as health_router
from app.core.config import settings
from app.core.db import engine
from app.core.rate_limit import RateLimitBackendUnavailable, RateLimiter
from app.modules.admin.router import router as admin_router
from app.modules.agent.router import router as agent_router
from app.modules.auth.router import router as auth_router
from app.modules.barriers.router import router as barriers_router
from app.modules.me.router import router as me_router
from app.modules.organizations.router import admin_router as organization_admin_router
from app.modules.organizations.router import router as organizations_router
from app.modules.places.router import router as places_router
from app.modules.profiles.router import catalog_router
from app.modules.profiles.router import router as profiles_router
from app.modules.routes.router import router as routes_router


RATE_LIMIT_POLICIES: dict[str, tuple[str, int, int]] = {
    "POST /v1/auth/login": ("auth-login", 10, 60),
    "POST /v1/auth/register": ("auth-register", 5, 3600),
    "POST /v1/auth/password/forgot": ("auth-password-forgot", 5, 3600),
    "POST /v1/auth/password/reset": ("auth-password-reset", 10, 3600),
    "POST /v1/auth/email/request": ("auth-email-request", 5, 3600),
    "POST /v1/barriers": ("barrier-create", 20, 60),
    "POST /v1/routes": ("route-create", 30, 60),
    "POST /v1/agent/plan": ("agent-plan", 20, 60),
    "POST /v1/agent/interpret": ("agent-interpret", 10, 60),
}


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings.check_production_safety()
    redis_client = Redis.from_url(settings.redis_url, decode_responses=True)
    app.state.rate_limiter = RateLimiter(redis_client, settings.environment)
    try:
        yield
    finally:
        await app.state.rate_limiter.close()
        await engine.dispose()


def create_app() -> FastAPI:
    app = FastAPI(
        title="OPEN PATH AI API",
        version="0.3.0",
        description="Erişilebilir yaşam ve hareketlilik platformu.",
        lifespan=lifespan,
    )

    @app.middleware("http")
    async def security_headers(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        response: Response
        policy = RATE_LIMIT_POLICIES.get(f"{request.method} {request.url.path}")
        if (
            policy is None
            and request.method == "POST"
            and request.url.path.startswith("/v1/agent/runs/")
            and request.url.path.endswith("/execute")
        ):
            policy = ("agent-execute", 10, 60)
        if policy is not None:
            client_host = request.client.host if request.client else "unknown"
            policy_name, limit, window_seconds = policy
            bucket = int(time()) // window_seconds
            limiter: RateLimiter = request.app.state.rate_limiter
            key = limiter.client_key(client_host, policy_name, bucket)
            try:
                allowed, retry_after = await limiter.allow(key, limit, window_seconds)
            except RateLimitBackendUnavailable:
                response = JSONResponse(
                    status_code=503,
                    content={"detail": "İstek güvenliği servisi geçici olarak kullanılamıyor."},
                    headers={"Retry-After": "5"},
                )
            else:
                if not allowed:
                    response = JSONResponse(
                        status_code=429,
                        content={"detail": "Çok fazla istek. Lütfen daha sonra tekrar deneyin."},
                        headers={"Retry-After": str(retry_after)},
                    )
                else:
                    response = await call_next(request)
        else:
            response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Permissions-Policy", "camera=(), microphone=(), geolocation=(self)"
        )
        if settings.environment == "prod":
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
            )
        return response

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID", "X-Device-Name"],
    )
    app.include_router(health_router)
    app.include_router(auth_router, prefix=settings.api_prefix)
    app.include_router(profiles_router, prefix=settings.api_prefix)
    app.include_router(me_router, prefix=settings.api_prefix)
    app.include_router(places_router, prefix=settings.api_prefix)
    app.include_router(barriers_router, prefix=settings.api_prefix)
    app.include_router(routes_router, prefix=settings.api_prefix)
    app.include_router(admin_router, prefix=settings.api_prefix)
    app.include_router(agent_router, prefix=settings.api_prefix)
    app.include_router(organizations_router, prefix=settings.api_prefix)
    app.include_router(organization_admin_router, prefix=settings.api_prefix)
    app.include_router(catalog_router, prefix=settings.api_prefix)
    return app


app = create_app()
