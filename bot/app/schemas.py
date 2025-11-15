from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class MaxUser(BaseModel):
    id: str = Field(alias="user_id")
    display_name: str | None = Field(default=None, alias="display_name")


class MaxMessage(BaseModel):
    chat_id: str
    user_id: str
    text: Optional[str] = None
    payload: Optional[Dict[str, Any]] = None
    type: str = "text"


class MaxUpdate(BaseModel):
    event: str
    message: MaxMessage
    raw: Dict[str, Any] = Field(default_factory=dict)

    class Config:
        extra = "allow"


class BotResponse(BaseModel):
    text: str
    keyboard: Optional[List[Dict[str, Any]]] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class PulsePreviewItem(BaseModel):
    title: str
    summary: str
    city: str
    score: float


class PulsePreview(BaseModel):
    header: str
    items: List[PulsePreviewItem]
