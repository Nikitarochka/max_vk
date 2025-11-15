from __future__ import annotations

from pathlib import Path
from typing import Iterable

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .api.routes import assignments, pulse, tasks, users
from .config import get_settings
from .database import init_db
from .seed import seed

settings = get_settings()
app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(users.router, prefix=settings.api_prefix)
app.include_router(tasks.router, prefix=settings.api_prefix)
app.include_router(assignments.router, prefix=settings.api_prefix)
app.include_router(pulse.router, prefix=settings.api_prefix)

def _discover_static_dir(candidates: Iterable[Path]) -> Path | None:
    for candidate in candidates:
        if candidate.is_dir() and any(candidate.iterdir()):
            return candidate
    return None


repo_root = Path(__file__).resolve().parents[2]
frontend_candidates = [
    repo_root / "application" / "dist",
    repo_root / "frontend" / "dist",  # legacy path
]
package_static = Path(__file__).parent / "static"
static_dir = _discover_static_dir([*frontend_candidates, package_static])

if static_dir:
    app.mount("/miniapp", StaticFiles(directory=static_dir, html=True), name="miniapp")


@app.on_event("startup")
def startup() -> None:
    init_db()
    seed()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
