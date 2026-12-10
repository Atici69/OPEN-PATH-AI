"""Kimlik doğrulama uçları: /v1/auth."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.db import get_session
from app.modules.auth import service
from app.modules.auth.deps import CurrentUser
from app.modules.auth.schemas import (
    LoginRequest,
    MessageOut,
    PasswordForgotRequest,
    PasswordResetRequest,
    RefreshRequest,
    RegisterRequest,
    TokenConfirmRequest,
    TokenDeliveryOut,
    TokenPair,
    UserOut,
)

router = APIRouter(prefix="/auth", tags=["auth"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]


def _to_http(error: service.AuthError) -> HTTPException:
    headers = {"Retry-After": str(error.retry_after)} if error.retry_after else None
    return HTTPException(status_code=error.status_code, detail=error.message, headers=headers)


def _delivery(raw_token: str | None) -> TokenDeliveryOut:
    """E-posta sağlayıcısı yok. Demo modunda belirteç yanıtta döner."""
    if settings.environment == "prod":
        return TokenDeliveryOut(
            delivery="not_configured",
            message="E-posta gönderimi yapılandırılmadı. Yöneticiye başvurun.",
        )
    return TokenDeliveryOut(
        delivery="demo",
        message="E-posta gönderimi yapılandırılmadı. Belirteç yalnız geliştirme ortamında döner.",
        debug_token=raw_token,
    )


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest, session: SessionDep) -> UserOut:
    try:
        user = await service.register(session, payload.email, payload.password)
    except service.AuthError as error:
        raise _to_http(error) from error
    return UserOut.model_validate(user)


@router.post("/login", response_model=TokenPair)
async def login(payload: LoginRequest, session: SessionDep, request: Request) -> TokenPair:
    try:
        user = await service.authenticate(session, payload.email, payload.password)
    except service.AuthError as error:
        raise _to_http(error) from error
    access_token, refresh_token, expires_in = await service.issue_tokens(
        session,
        user,
        device_name=request.headers.get("X-Device-Name"),
        user_agent=request.headers.get("User-Agent"),
    )
    return TokenPair(
        access_token=access_token, refresh_token=refresh_token, expires_in=expires_in
    )


@router.post("/refresh", response_model=TokenPair)
async def refresh(payload: RefreshRequest, session: SessionDep) -> TokenPair:
    try:
        access_token, refresh_token, expires_in = await service.rotate_refresh_token(
            session, payload.refresh_token
        )
    except service.AuthError as error:
        raise _to_http(error) from error
    return TokenPair(
        access_token=access_token, refresh_token=refresh_token, expires_in=expires_in
    )


@router.post("/logout", response_model=MessageOut, status_code=status.HTTP_200_OK)
async def logout(payload: RefreshRequest, session: SessionDep, response: Response) -> MessageOut:
    await service.revoke_refresh_token(session, payload.refresh_token)
    response.headers["Cache-Control"] = "no-store"
    return MessageOut(message="Çıkış yapıldı.")


@router.post("/email/request", response_model=TokenDeliveryOut)
async def request_email_verification(user: CurrentUser, session: SessionDep) -> TokenDeliveryOut:
    try:
        raw = await service.request_email_verification(session, user)
    except service.AuthError as error:
        raise _to_http(error) from error
    return _delivery(raw)


@router.post("/email/confirm", response_model=MessageOut)
async def confirm_email(payload: TokenConfirmRequest, session: SessionDep) -> MessageOut:
    try:
        await service.confirm_email_verification(session, payload.token)
    except service.AuthError as error:
        raise _to_http(error) from error
    return MessageOut(message="E-posta doğrulandı.")


@router.post("/password/forgot", response_model=TokenDeliveryOut)
async def forgot_password(payload: PasswordForgotRequest, session: SessionDep) -> TokenDeliveryOut:
    raw = await service.request_password_reset(session, payload.email)
    return _delivery(raw)


@router.post("/password/reset", response_model=MessageOut)
async def reset_password(payload: PasswordResetRequest, session: SessionDep) -> MessageOut:
    try:
        await service.reset_password(session, payload.token, payload.new_password)
    except service.AuthError as error:
        raise _to_http(error) from error
    return MessageOut(message="Parola güncellendi. Tüm oturumlar kapatıldı.")
