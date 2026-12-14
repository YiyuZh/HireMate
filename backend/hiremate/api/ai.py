"""Optional AI reviewer configuration and connectivity test endpoints."""

from __future__ import annotations

import os
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..deps import get_current_user, get_db, require_csrf
from ..models import AISetting, User, utcnow
from ..schemas import AISettingsUpdateRequest, AITestConnectionRequest, serialize_ai_setting
from ..screening.ai_reviewer import AIReviewerConfig, PROVIDER_DEFAULTS, check_ai_connection

router = APIRouter(prefix="/ai")


@router.get("/settings")
def get_ai_settings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    setting = db.scalar(select(AISetting).where(AISetting.user_id == current_user.id))
    return {
        "settings": serialize_ai_setting(setting),
        "providers": {
            key: {
                "default_model": meta["model"],
                "default_api_base": meta["api_base"],
                "env_configured": bool(meta["env_var"] and os.getenv(meta["env_var"], "").strip()),
            }
            for key, meta in PROVIDER_DEFAULTS.items()
        },
    }


@router.put("/settings", dependencies=[Depends(require_csrf)])
def update_ai_settings(
    payload: AISettingsUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    setting = db.scalar(select(AISetting).where(AISetting.user_id == current_user.id))
    if setting is None:
        setting = AISetting(user_id=current_user.id)
    setting.enabled = payload.enabled
    setting.provider = payload.provider
    setting.model = payload.model.strip() or PROVIDER_DEFAULTS[payload.provider]["model"]
    setting.api_base = payload.api_base.strip()
    setting.updated_at = utcnow()
    db.add(setting)
    db.commit()
    db.refresh(setting)
    return {"settings": serialize_ai_setting(setting)}


@router.post("/test-connection", dependencies=[Depends(require_csrf)])
def test_connection(
    payload: AITestConnectionRequest,
    _current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    cfg = AIReviewerConfig(
        enabled=True,
        provider=payload.provider,
        model=payload.model,
        api_base=payload.api_base,
        api_key=payload.api_key,
    )
    return check_ai_connection(cfg)
