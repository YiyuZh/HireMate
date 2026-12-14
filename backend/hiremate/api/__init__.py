"""API router assembly for HireMate v2."""

from __future__ import annotations

from fastapi import APIRouter

from . import ai, auth, candidates, jobs, system

api_router = APIRouter(prefix="/api")
api_router.include_router(system.router, tags=["system"])
api_router.include_router(auth.router, tags=["auth"])
api_router.include_router(jobs.router, tags=["jobs"])
api_router.include_router(candidates.router, tags=["candidates"])
api_router.include_router(ai.router, tags=["ai"])
