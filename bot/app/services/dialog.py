from __future__ import annotations

from typing import List

from sqlmodel import Session, select

from ..config import Settings, get_settings
from ..database import get_session as get_db_session
from ..models import DialogSession
from ..schemas import BotResponse, MaxUpdate
from .backend import BackendClient


class DialogManager:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.backend = BackendClient(self.settings)

    def _load_session(self, db: Session, max_user_id: str) -> DialogSession:
        session_obj = db.exec(select(DialogSession).where(DialogSession.max_user_id == max_user_id)).first()
        if session_obj:
            return session_obj
        session_obj = DialogSession(max_user_id=max_user_id, current_state="city", data={})
        db.add(session_obj)
        db.commit()
        db.refresh(session_obj)
        return session_obj

    async def handle_update(self, update: MaxUpdate) -> List[BotResponse]:
        if update.event not in {"message", "bot_message"}:
            return [BotResponse(text="Приняли событие")]

        text = (update.message.text or "").strip()
        max_user_id = update.message.user_id
        with get_db_session() as db:
            session_obj = self._load_session(db, max_user_id)
            if text.lower() in {"/start", "старт", "начать"}:
                return [self._reset_session(db, session_obj)]
            if text.lower() in {"помощь", "help"}:
                return [self._help_response(session_obj)]
            if text.lower() in {"пульс", "pulse"} and session_obj.backend_user_id:
                return await self._pulse_response(session_obj)
            if text.lower() in {"задачи", "tasks"} and session_obj.backend_user_id:
                return await self._city_tasks_response(session_obj)
            return await self._process_state(db, session_obj, text, update)

    def _reset_session(self, db: Session, session_obj: DialogSession) -> BotResponse:
        session_obj.current_state = "city"
        session_obj.data = {}
        session_obj.backend_user_id = None
        db.add(session_obj)
        db.commit()
        db.refresh(session_obj)
        return BotResponse(
            text="Привет! Я помогу подобрать задания. Сначала укажи город, где ты чаще всего.",
        )

    def _help_response(self, session_obj: DialogSession) -> BotResponse:
        if session_obj.backend_user_id:
            tail = "Напиши \"пульс\" чтобы получить новые рекомендации или \"задачи\" чтобы увидеть активности по твоему городу."
        else:
            tail = "Пройди короткий онбординг: город → интересы → формат → свободное время."
        return BotResponse(text=f"Я Compassion Loop. {tail}")

    async def _process_state(
        self,
        db: Session,
        session_obj: DialogSession,
        text: str,
        update: MaxUpdate,
    ) -> List[BotResponse]:
        state = session_obj.current_state
        if state == "city":
            if not text:
                return [BotResponse(text="Напиши город текстом")]
            session_obj.data["city"] = text.title()
            session_obj.current_state = "focus"
            self._save(db, session_obj)
            options = ", ".join(self.settings.focus_options)
            return [BotResponse(text=f"Отлично! Теперь напиши направления через запятую. Например: {options}.")]
        if state == "focus":
            tags = [tag.strip().lower() for tag in text.split(",") if tag.strip()]
            if not tags:
                return [BotResponse(text="Нужен хотя бы один интерес.")]
            normalized = []
            for tag in tags:
                match = next((opt for opt in self.settings.focus_options if opt.lower() == tag), None)
                normalized.append(match or tag)
            session_obj.data["focus_tags"] = normalized
            session_obj.current_state = "modes"
            self._save(db, session_obj)
            modes = ", ".join(self.settings.mode_options)
            return [BotResponse(text=f"Какие форматы подходят? Напиши через запятую: {modes}.")]
        if state == "modes":
            modes = [mode.strip().lower() for mode in text.split(",") if mode.strip()]
            normalized = []
            for mode in modes:
                match = next((opt for opt in self.settings.mode_options if opt.lower() == mode), None)
                if match:
                    normalized.append(match)
            if not normalized:
                return [BotResponse(text="Выбери хотя бы один формат из списка: online, offline, hybrid.")]
            session_obj.data["preferred_modes"] = normalized
            session_obj.current_state = "availability"
            self._save(db, session_obj)
            return [BotResponse(text="Сколько минут можешь уделять в неделю? Напиши число от 15 до 240.")]
        if state == "availability":
            try:
                minutes = int(text)
            except ValueError:
                return [BotResponse(text="Нужно число минут.")]
            minutes = max(15, min(240, minutes))
            session_obj.data["availability_minutes"] = minutes
            session_obj.current_state = "completed"
            self._save(db, session_obj)
            message_block = update.raw.get("message", {}) if isinstance(update.raw.get("message"), dict) else {}
            display_name = (
                update.raw.get("user", {}).get("display_name")
                or message_block.get("author", {}).get("display_name")
                or update.message.user_id
            )
            payload = {
                "max_user_id": session_obj.max_user_id,
                "display_name": display_name,
                "city": session_obj.data["city"],
                "availability_minutes": minutes,
                "preferred_modes": session_obj.data["preferred_modes"],
                "focus_tags": session_obj.data["focus_tags"],
                "motivation": "собрал профиль через бота",
            }
            backend_user = await self.backend.register_user(payload)
            session_obj.backend_user_id = backend_user["id"]
            self._save(db, session_obj)
            pulse_messages = await self._pulse_response(session_obj)
            intro = BotResponse(text="Готово! Держи первые рекомендации.")
            return [intro] + pulse_messages
        return [BotResponse(text="Напиши \"пульс\" чтобы получить рекомендации.")]

    def _save(self, db: Session, session_obj: DialogSession) -> None:
        db.add(session_obj)
        db.commit()
        db.refresh(session_obj)

    async def _pulse_response(self, session_obj: DialogSession) -> List[BotResponse]:
        if not session_obj.backend_user_id:
            return [BotResponse(text="Сначала заполни профиль (команда /start).")]
        pulse = await self.backend.get_pulse(session_obj.backend_user_id)
        parts = []
        for item in pulse["recommended"][:3]:
            task = item["task"]
            parts.append(
                f"• {task['title']} ({task['mode']}, {task['duration_minutes']} мин) — {item['reason']}"
            )
        text = "\n".join(parts) if parts else "Пока нет подходящих задач, попробуй позже."
        return [BotResponse(text=text)]

    async def _city_tasks_response(self, session_obj: DialogSession) -> List[BotResponse]:
        tasks = await self.backend.list_tasks()
        city = session_obj.data.get("city", "")
        city_tasks = [task for task in tasks if task["location_city"].lower() == city.lower()]
        if not city_tasks:
            return [BotResponse(text="Пока нет активностей в твоём городе, но ты можешь помочь онлайн.")]
        lines = [
            f"• {task['title']} — {task['summary']} (прогресс {task['capacity_progress']}/{task['capacity_total']})"
            for task in city_tasks[:3]
        ]
        return [BotResponse(text="\n".join(lines))]
