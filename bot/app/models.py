from __future__ import annotations

from typing import Optional

from sqlalchemy import Column
from sqlalchemy.dialects.sqlite import JSON
from sqlmodel import Field, SQLModel


class DialogSession(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    max_user_id: str = Field(index=True, unique=True)
    current_state: str = Field(default="idle")
    data: dict = Field(default_factory=dict, sa_column=Column(JSON))
    backend_user_id: Optional[int] = None
