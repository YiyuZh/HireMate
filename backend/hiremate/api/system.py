"""Health check and public role profile metadata endpoints."""

from __future__ import annotations

import os
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..config import Settings
from ..deps import get_db, get_settings
from ..screening.loader import check_ocr_capabilities
from ..screening.profiles import DIMENSION_LABELS, HARD_GATES, PROFILES

router = APIRouter()


@router.get("/health")
def health_check(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    db_ok = True
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_ok = False

    env_providers = {
        "deepseek": bool(os.getenv("DEEPSEEK_API_KEY", "").strip()),
        "openai": bool(os.getenv("OPENAI_API_KEY", "").strip()),
        "custom": bool(os.getenv("HIREMATE_LLM_API_KEY", "").strip()),
    }
    return {
        "status": "ok" if db_ok else "degraded",
        "version": settings.version,
        "db": "ok" if db_ok else "error",
        "demo_enabled": settings.demo_enabled,
        "allow_registration": settings.allow_registration,
        "ocr": check_ocr_capabilities(),
        "ai_env_providers": env_providers,
    }


@router.get("/profiles")
def list_profiles() -> dict[str, Any]:
    return {
        "dimensions": DIMENSION_LABELS,
        "hard_gates": HARD_GATES,
        "profiles": [profile.to_public() for profile in PROFILES.values()],
    }
