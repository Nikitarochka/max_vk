from __future__ import annotations

from typing import Any, Dict, List

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status

from ..config import Settings, get_settings
from ..schemas import BotResponse, MaxMessage, MaxUpdate
from ..services.dialog import DialogManager

router = APIRouter()


def current_settings() -> Settings:
    return get_settings()


def build_update(payload: Dict[str, Any]) -> MaxUpdate:
    message_payload = payload.get("message") or payload.get("payload", {}).get("message")
    if not message_payload:
        raise ValueError("missing message payload")
    normalized_message = {
        "chat_id": message_payload.get("chat_id") or message_payload.get("chat", {}).get("id", "unknown"),
        "user_id": message_payload.get("user_id")
        or message_payload.get("from")
        or message_payload.get("author", {}).get("id")
        or payload.get("user", {}).get("id")
        or "unknown",
        "text": message_payload.get("text"),
        "payload": message_payload.get("payload"),
        "type": message_payload.get("type", "text"),
    }
    message = MaxMessage(**normalized_message)
    return MaxUpdate(event=payload.get("event", "message"), message=message, raw=payload)


@router.post("/webhook")
async def webhook(
    request: Request,
    payload: Dict[str, Any],
    settings: Settings = Depends(current_settings),
    x_max_bot_token: str | None = Header(default=None, convert_underscores=False),
) -> Dict[str, Any]:
    secret = x_max_bot_token or request.headers.get(settings.webhook_secret_header)
    if settings.bot_token and secret != settings.bot_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid webhook token")
    try:
        update = build_update(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    manager = DialogManager(settings)
    responses = await manager.handle_update(update)
    return {"messages": [resp.model_dump() for resp in responses]}
