from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from ...models import User
from ...schemas import ImpactFeedResponse, PulseResponse
from ...services.pulse import build_pulse, impact_feed
from ..deps import db_session, verify_bot_token

router = APIRouter(prefix="/pulse", tags=["pulse"], dependencies=[Depends(verify_bot_token)])


@router.get("/{user_id}", response_model=PulseResponse)
def get_pulse(user_id: int, session: Session = Depends(db_session)) -> PulseResponse:
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="user not found")
    return build_pulse(session, user)


@router.get("/impact/feed", response_model=ImpactFeedResponse)
def get_impact_feed(session: Session = Depends(db_session)) -> ImpactFeedResponse:
    stories = impact_feed(session)
    return ImpactFeedResponse(stories=stories)
