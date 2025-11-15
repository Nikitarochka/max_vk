from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from ...models import Task
from ...schemas import TaskRead
from ..deps import db_session, verify_bot_token

router = APIRouter(prefix="/tasks", tags=["tasks"], dependencies=[Depends(verify_bot_token)])


@router.get("/", response_model=list[TaskRead])
def list_all_tasks(session: Session = Depends(db_session)) -> list[TaskRead]:
    tasks = session.exec(select(Task)).all()
    return [TaskRead.model_validate(task) for task in tasks]


@router.get("/{task_id}", response_model=TaskRead)
def get_task(task_id: str, session: Session = Depends(db_session)) -> TaskRead:
    task = session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="task not found")
    return TaskRead.model_validate(task)
