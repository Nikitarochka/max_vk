from __future__ import annotations

from typing import Any, Dict, Optional

import httpx

from ..config import Settings, get_settings


class MaxAPIClient:
    """Обертка над REST API MAX для long polling и отправки сообщений."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.base_url = self.settings.max_api_base_url.rstrip("/")
        self.headers = {"Authorization": self.settings.bot_token}

    async def fetch_updates(self, *, marker: Optional[int] = None) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "limit": self.settings.long_poll_limit,
            "timeout": self.settings.long_poll_timeout,
        }
        if marker is not None:
            params["marker"] = marker
        timeout = self.settings.long_poll_timeout + 10
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.get(f"{self.base_url}/updates", headers=self.headers, params=params)
        response.raise_for_status()
        return response.json()

    async def send_message(self, chat_id: str, text: str, *, notify: bool = True) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "chat_id": chat_id,
            "text": text,
            "notify": notify,
        }
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.post(f"{self.base_url}/messages", headers=self.headers, json=payload)
        response.raise_for_status()
        return response.json()
