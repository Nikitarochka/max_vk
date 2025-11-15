from __future__ import annotations

from typing import Iterable, List

from sqlmodel import Session, select

from ..models import Assignment, Task, User


def list_tasks(session: Session, *, tags: Iterable[str] | None = None, mode: str | None = None) -> List[Task]:
    query = select(Task)
    if tags:
        for tag in tags:
            query = query.where(Task.tags.contains([tag]))
    if mode:
        query = query.where(Task.mode == mode)
    return session.exec(query).all()


def get_task(session: Session, task_id: str) -> Task | None:
    return session.get(Task, task_id)


def assign_task(session: Session, user: User, task: Task) -> Assignment:
    assignment = Assignment(user_id=user.id, task_id=task.id)
    session.add(assignment)
    session.commit()
    session.refresh(assignment)
    return assignment


def update_assignment(session: Session, assignment: Assignment, *, status: str, proof_url: str | None = None, impact_note: str | None = None) -> Assignment:
    assignment.status = status
    assignment.proof_url = proof_url
    assignment.impact_note = impact_note
    session.add(assignment)
    session.commit()
    session.refresh(assignment)
    return assignment
