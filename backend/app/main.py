"""iNav - FastAPI application entrypoint."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import __version__
from .config import settings
from .database import SessionLocal, init_db
from .routers import (
    admin_categories,
    admin_links,
    admin_settings,
    admin_transfer,
    admin_users,
    ai,
    auth,
    public,
    quick_add,
    stats,
)
from .seed import seed_database

logging.basicConfig(
    level=logging.DEBUG if settings.app.get("debug") else logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("inav")


@asynccontextmanager
async def lifespan(_: FastAPI):
    logger.info("Starting iNav %s (database=%s)", __version__, settings.db_type)
    if "please-change" in settings.secret_key or "change-this" in settings.secret_key:
        logger.warning(
            "security.secret_key still uses the example value in config.yaml; "
            "please change it before exposing iNav to the internet."
        )
    init_db()
    with SessionLocal() as db:
        seed_database(db)
    logger.info("iNav is ready - http://127.0.0.1:%s", settings.app.get("port", 8000))
    yield
    logger.info("iNav stopped")


app = FastAPI(
    title="iNav API",
    version=__version__,
    description="A clean, self-hosted bookmark navigation manager (FastAPI + Vue 3).",
    lifespan=lifespan,
)

allowed_origins = settings.app.get("cors_origins") or []
app.add_middleware(
    CORSMiddleware,
    allow_origins=[str(origin) for origin in allowed_origins],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(public.router)
app.include_router(quick_add.router)
app.include_router(stats.router)
app.include_router(admin_categories.router)
app.include_router(admin_links.router)
app.include_router(admin_users.router)
app.include_router(admin_settings.router)
app.include_router(admin_transfer.router)
app.include_router(ai.router)


@app.get("/api/health", tags=["meta"])
def health():
    return {"status": "ok", "app": "iNav", "version": __version__}


DIST_DIR: Path = settings.frontend_dist
ASSETS_DIR = DIST_DIR / "assets"
if ASSETS_DIR.exists():
    app.mount("/assets", StaticFiles(directory=ASSETS_DIR), name="assets")


@app.get("/{full_path:path}", include_in_schema=False)
def spa(full_path: str, request: Request):
    """Serve the built Vue SPA, with a helpful message before the first build."""
    if full_path == "api" or full_path.startswith("api/"):
        return JSONResponse(status_code=404, content={"detail": "接口不存在"})

    if DIST_DIR.exists():
        candidate = (DIST_DIR / full_path).resolve()
        try:
            candidate.relative_to(DIST_DIR.resolve())
        except ValueError:
            return JSONResponse(status_code=404, content={"detail": "Not found"})
        if candidate.is_file():
            return FileResponse(candidate)

        index = DIST_DIR / "index.html"
        if index.exists():
            if full_path in {"favicon.ico", "robots.txt"}:
                return JSONResponse(status_code=404, content={"detail": "Not found"})
            return FileResponse(index)

    if full_path in {"", "index.html"}:
        return JSONResponse(
            {
                "app": "iNav",
                "version": __version__,
                "message": "前端尚未构建。请在 frontend 目录运行 pnpm install && pnpm build，"
                "或使用 pnpm dev 进行开发。",
                "api_docs": "/docs",
            }
        )
    return JSONResponse(status_code=404, content={"detail": "前端尚未构建"})
