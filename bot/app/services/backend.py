from __future__ import annotations

from typing import Any, Dict, List

import httpx

from ..config import Settings, get_settings


class BackendClient:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.headers = {"X-MAX-BOT-TOKEN": self.settings.backend_token}

    async def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.request(
                method,
                f"{self.settings.backend_base_url}{path}",
                headers={**self.headers, **kwargs.pop("headers", {})},
                **kwargs,
            )
        response.raise_for_status()
        if response.text:
            return response.json()
        return None

    async def register_user(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return await self._request("POST", "/users/", json=payload)

    async def get_pulse(self, user_id: int) -> Dict[str, Any]:
        return await self._request("GET", f"/pulse/{user_id}")

    async def list_tasks(self) -> List[Dict[str, Any]]:
        return await self._request("GET", "/tasks/")
