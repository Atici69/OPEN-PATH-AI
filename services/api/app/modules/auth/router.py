"""Kimlik doğrulama uçları: /v1/auth."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.modules.auth import service
from app.modules.auth.schemas import (
    LoginRequest,
    MessageOut,
    RefreshRequest,
    RegisterRequest,
    TokenPair,
    UserOut,
)

router = APIRouter(prefix="/auth", tags=["auth"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]


def _to_http(error: service.AuthError) -> HTTPException:
    headers = {"Retry-After": str(error.retry_after)} if error.retry_after else None
    return HTTPException(status_code=error.status_code, detail=error.message, headers=headers)


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest, session: SessionDep) -> UserOut:
    try:
        user = await service.register(session, payload.email, payload.password)
    except service.AuthError as error:
        raise _to_http(error) from error
    return UserOut.model_validate(user)


@router.post("/login", response_model=TokenPair)
async def login(payload: LoginRequest, session: SessionDep) -> TokenPair:
    try:
        user = await service.authenticate(session, payload.email, payload.password)
    except service.AuthError as error:
        raise _to_http(error) from error
    access_token, refresh_token, expires_in = await service.issue_tokens(session, user)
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
