from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from ...models import User
from ...schemas import UserCreate, UserRead
from ..deps import db_session, verify_bot_token

router = APIRouter(prefix="/users", tags=["users"], dependencies=[Depends(verify_bot_token)])


@router.post("/", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register_user(payload: UserCreate, session: Session = Depends(db_session)) -> UserRead:
    existing = session.exec(select(User).where(User.max_user_id == payload.max_user_id)).first()
    if existing:
        return UserRead.model_validate(existing)
    user = User(**payload.model_dump())
    session.add(user)
    session.commit()
    session.refresh(user)
    return UserRead.model_validate(user)


@router.get("/{user_id}", response_model=UserRead)
def fetch_user(user_id: int, session: Session = Depends(db_session)) -> UserRead:
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="user not found")
    return UserRead.model_validate(user)
