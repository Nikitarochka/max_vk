from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict

from .config import Settings, get_settings
from .schemas import MaxMessage, MaxUpdate
from .services.dialog import DialogManager
from .services.max_api import MaxAPIClient

logger = logging.getLogger("max-bot-poller")


def _normalize_chat_id(message: Dict[str, Any]) -> str:
    recipient = message.get("recipient") or {}
    chat_id = recipient.get("chat_id") or recipient.get("id")
    if chat_id is not None:
        return str(chat_id)
    link = message.get("chat") or {}
    if link.get("chat_id"):
        return str(link["chat_id"])
    return str(message.get("chat_id") or message.get("message_id") or "unknown")


def _normalize_user_id(message: Dict[str, Any]) -> str:
    sender = message.get("sender") or {}
    sender_id = sender.get("user_id") or sender.get("id")
    return str(sender_id or "unknown")


def adapt_update(api_update: Dict[str, Any]) -> MaxUpdate:
    message = api_update.get("message") or {}
    body = message.get("body") or {}
    normalized_message = MaxMessage(
        chat_id=_normalize_chat_id(message),
        user_id=_normalize_user_id(message),
        text=body.get("text"),
        payload=body.get("payload"),
        type=body.get("type", "text"),
    )
    return MaxUpdate(event=api_update.get("update_type", "message"), message=normalized_message, raw=api_update)


async def handle_updates(client: MaxAPIClient, manager: DialogManager, settings: Settings) -> None:
    marker: int | None = None
    logger.info("Запускаем long polling для MAX API %s", settings.max_api_base_url)
    while True:
        try:
            response = await client.fetch_updates(marker=marker)
            marker = response.get("marker", marker)
            for update in response.get("updates", []):
                if update.get("update_type") != "message_created":
                    continue
                adapted = adapt_update(update)
                responses = await manager.handle_update(adapted)
                for reply in responses:
                    if reply.text:
                        await client.send_message(adapted.message.chat_id, reply.text)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.exception("Ошибка в long polling: %s", exc)
            await asyncio.sleep(settings.long_poll_retry_delay)


async def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    settings = get_settings()
    client = MaxAPIClient(settings)
    manager = DialogManager(settings)
    await handle_updates(client, manager, settings)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Остановка poller по Ctrl+C")
