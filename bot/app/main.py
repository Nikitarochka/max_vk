from __future__ import annotations

from fastapi import FastAPI

from .api.routes import router
from .config import get_settings
from .database import init_db

settings = get_settings()
app = FastAPI(title=settings.app_name)
app.include_router(router, prefix="/bot", tags=["max-bot"])


@app.on_event("startup")
def startup() -> None:
    init_db()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
