"""Hesap uçları: profil bilgisi, oturumlar, silme, dışa aktarma."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.modules.auth import service
from app.modules.auth.deps import CurrentUser
from app.modules.auth.schemas import MessageOut, UserOut
from app.modules.profiles.schemas import SessionOut

router = APIRouter(prefix="/me", tags=["account"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]


@router.get("", response_model=UserOut)
async def read_me(user: CurrentUser) -> UserOut:
    return UserOut.model_validate(user)


@router.get("/sessions", response_model=list[SessionOut])
async def list_sessions(user: CurrentUser, session: SessionDep) -> list[SessionOut]:
    sessions = await service.list_sessions(session, user)
    return [SessionOut.model_validate(item) for item in sessions]


@router.delete("/sessions/{session_id}", response_model=MessageOut)
async def delete_session(session_id: str, user: CurrentUser, session: SessionDep) -> MessageOut:
    await service.revoke_session(session, user, session_id)
    return MessageOut(message="Oturum kapatıldı.")


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
async def delete_account(user: CurrentUser, session: SessionDep, response: Response) -> None:
    await service.delete_account(session, user)
    response.headers["Cache-Control"] = "no-store"


@router.get("/export")
async def export_account(user: CurrentUser, session: SessionDep) -> dict[str, Any]:
    return await service.export_account(session, user)
