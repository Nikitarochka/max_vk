from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class UserBase(BaseModel):
    max_user_id: str = Field(..., description="Уникальный идентификатор пользователя в MAX")
    display_name: str
    city: str
    availability_minutes: int = Field(ge=15, le=240)
    preferred_modes: List[str]
    focus_tags: List[str]
    motivation: str | None = None


class UserCreate(UserBase):
    pass


class UserRead(UserBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class TaskRead(BaseModel):
    id: str
    title: str
    summary: str
    description: str
    category: str
    mode: str
    duration_minutes: int
    impact_score: int
    fund_name: str
    fund_url: str
    trust_level: str
    location_city: str
    location_lat: float | None = None
    location_lon: float | None = None
    tags: List[str]
    proof_type: str
    capacity_total: int
    capacity_progress: int
    story_snippet: str
    is_remote: bool

    class Config:
        from_attributes = True


class AssignmentCreate(BaseModel):
    user_id: int
    task_id: str


class AssignmentStatusUpdate(BaseModel):
    status: str
    proof_url: str | None = None
    impact_note: str | None = None


class AssignmentRead(BaseModel):
    id: int
    user_id: int
    task_id: str
    status: str
    proof_url: str | None = None
    impact_note: str | None = None
    created_at: datetime

    class Config:
        from_attributes = True


class ImpactLogRead(BaseModel):
    id: int
    user_id: int
    task_id: str
    points_delta: int
    headline: str
    narrative: str
    created_at: datetime

    class Config:
        from_attributes = True


class PulseTaskPayload(BaseModel):
    task: TaskRead
    affinity_score: float
    reason: str


class PulseSummary(BaseModel):
    actions_due_this_week: int
    minutes_commitment: int
    potential_points: int


class PulseResponse(BaseModel):
    user: UserRead
    recommended: List[PulseTaskPayload]
    quick_actions: List[str]
    summary: PulseSummary


class ImpactStory(BaseModel):
    title: str
    excerpt: str
    fund_name: str
    media_url: str | None = None


class ImpactFeedResponse(BaseModel):
    stories: List[ImpactStory]
