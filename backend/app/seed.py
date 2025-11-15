from __future__ import annotations

import json
from pathlib import Path

from sqlmodel import Session, select

from .database import engine
from .models import ImpactLog, Task

DATA_PATH = Path(__file__).parent / "data" / "tasks.json"


def seed() -> None:
    if not DATA_PATH.exists():
        raise FileNotFoundError(DATA_PATH)
    payload = json.loads(DATA_PATH.read_text(encoding="utf-8-sig"))
    with Session(engine) as session:
        existing_ids = {task_id for task_id in session.exec(select(Task.id)).all()}
        for task_data in payload.get("tasks", []):
            if task_data["id"] in existing_ids:
                continue
            task = Task(**task_data)
            session.add(task)
        for log_data in payload.get("impact_logs", []):
            session.add(ImpactLog(**log_data))
        session.commit()


if __name__ == "__main__":
    seed()
