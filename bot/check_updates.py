from __future__ import annotations

import asyncio

from app.config import get_settings
from app.services.max_api import MaxAPIClient


async def main() -> None:
    settings = get_settings()
    client = MaxAPIClient(settings)
    response = await client.fetch_updates()
    print("marker:", response.get("marker"))
    print("updates:", len(response.get("updates", [])))


if __name__ == "__main__":
    asyncio.run(main())
