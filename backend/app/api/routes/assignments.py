from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from ...models import Assignment, Task, User
from ...schemas import AssignmentCreate, AssignmentRead, AssignmentStatusUpdate
from ..deps import db_session, verify_bot_token

router = APIRouter(prefix="/assignments", tags=["assignments"], dependencies=[Depends(verify_bot_token)])


@router.post("/", response_model=AssignmentRead, status_code=status.HTTP_201_CREATED)
def create_assignment(payload: AssignmentCreate, session: Session = Depends(db_session)) -> AssignmentRead:
    user = session.get(User, payload.user_id)
    task = session.get(Task, payload.task_id)
    if not user or not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="user or task missing")
    assignment = Assignment(user_id=user.id, task_id=task.id)
    session.add(assignment)
    session.commit()
    session.refresh(assignment)
    return AssignmentRead.model_validate(assignment)


@router.get("/user/{user_id}", response_model=list[AssignmentRead])
def list_user_assignments(user_id: int, session: Session = Depends(db_session)) -> list[AssignmentRead]:
    query = select(Assignment).where(Assignment.user_id == user_id)
    assignments = session.exec(query).all()
    return [AssignmentRead.model_validate(item) for item in assignments]


@router.patch("/{assignment_id}", response_model=AssignmentRead)
def update_status(assignment_id: int, payload: AssignmentStatusUpdate, session: Session = Depends(db_session)) -> AssignmentRead:
    assignment = session.get(Assignment, assignment_id)
    if not assignment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="assignment not found")
    assignment.status = payload.status
    assignment.proof_url = payload.proof_url
    assignment.impact_note = payload.impact_note
    session.add(assignment)
    session.commit()
    session.refresh(assignment)
    return AssignmentRead.model_validate(assignment)
