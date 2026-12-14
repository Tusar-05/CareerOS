"""FastAPI entrypoint for CareerOS backend."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import Settings, get_settings
from .routers.api_v1 import router as api_v1_router
from .state import create_app_state


def create_app(settings: Settings | None = None) -> FastAPI:
    cfg = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.careeros = create_app_state(cfg)
        yield

    app = FastAPI(
        title=cfg.app_title,
        version=cfg.app_version,
        description="CareerOS — AI-Powered Student Skill and Career Intelligence Platform API",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(api_v1_router)
    return app


app = create_app()
