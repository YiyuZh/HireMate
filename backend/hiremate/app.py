"""FastAPI application factory for HireMate v2."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api import api_router
from .config import Settings
from .db import create_db_engine, init_database
from .seed import ensure_admin_user, ensure_demo_workspace


def create_app(settings: Settings | None = None) -> FastAPI:
    cfg = settings or Settings()
    engine = create_db_engine(cfg.database_url)
    session_factory = init_database(engine)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        with session_factory() as db:
            ensure_admin_user(db, cfg)
            if cfg.demo_enabled:
                ensure_demo_workspace(db)
        yield
        engine.dispose()

    app = FastAPI(
        title=cfg.app_name,
        version=cfg.version,
        lifespan=lifespan,
    )
    app.state.settings = cfg
    app.state.engine = engine
    app.state.session_factory = session_factory

    if cfg.dev_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=cfg.dev_origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    app.include_router(api_router)
    return app
