from __future__ import annotations

from fastapi import Depends, Header, HTTPException, status
from sqlmodel import Session

from ..config import Settings, get_settings
from ..database import get_session


def current_settings() -> Settings:
    return get_settings()


def db_session() -> Session:
    with get_session() as session:
        yield session


def verify_bot_token(
    settings: Settings = Depends(current_settings),
    x_max_bot_token: str | None = Header(default=None),
) -> None:
    if settings.max_bot_token and x_max_bot_token != settings.max_bot_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid bot token")
