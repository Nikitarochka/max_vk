from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from sqlalchemy import Column
from sqlalchemy.dialects.sqlite import JSON
from sqlmodel import Field, SQLModel


class TimeStamped(SQLModel):
    created_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)


class User(TimeStamped, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    max_user_id: str = Field(index=True, unique=True, nullable=False)
    display_name: str
    city: str
    availability_minutes: int = Field(default=60, ge=15)
    preferred_modes: List[str] = Field(sa_column=Column(JSON))
    focus_tags: List[str] = Field(sa_column=Column(JSON))
    motivation: str | None = None


class Team(TimeStamped, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    city: str
    monthly_goal_points: int = Field(default=100)
    invite_code: str = Field(index=True, unique=True)


class Task(TimeStamped, table=True):
    id: str = Field(primary_key=True)
    title: str
    summary: str
    description: str
    category: str = Field(index=True)
    mode: str = Field(index=True)
    duration_minutes: int
    impact_score: int
    fund_name: str
    fund_url: str
    trust_level: str
    location_city: str
    location_lat: float | None = None
    location_lon: float | None = None
    tags: List[str] = Field(sa_column=Column(JSON))
    proof_type: str
    capacity_total: int
    capacity_progress: int
    story_snippet: str
    is_remote: bool = False


class Assignment(TimeStamped, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    task_id: str = Field(foreign_key="task.id")
    status: str = Field(default="claimed", index=True)
    proof_url: str | None = None
    impact_note: str | None = None


class ImpactLog(TimeStamped, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    task_id: str = Field(foreign_key="task.id")
    points_delta: int
    headline: str
    narrative: str
