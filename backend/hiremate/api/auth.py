"""Authentication endpoints: login, demo workspace login, register, logout, me."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import Settings
from ..deps import get_current_user, get_db, get_settings, require_csrf
from ..models import User
from ..schemas import LoginRequest, RegisterRequest, serialize_user
from ..security import create_access_token, hash_password, new_csrf_token, verify_password
from ..seed import ensure_demo_workspace

router = APIRouter(prefix="/auth")


def _set_auth_cookies(response: Response, *, user: User, settings: Settings) -> str:
    token = create_access_token(user_id=user.id, username=user.username, role=user.role, settings=settings)
    csrf = new_csrf_token()
    max_age = settings.access_token_hours * 3600
    response.set_cookie(
        key=settings.access_cookie_name,
        value=token,
        httponly=True,
        secure=settings.secure_cookies,
        samesite=settings.same_site,  # type: ignore[arg-type]
        max_age=max_age,
        path="/",
    )
    response.set_cookie(
        key=settings.csrf_cookie_name,
        value=csrf,
        httponly=False,
        secure=settings.secure_cookies,
        samesite=settings.same_site,  # type: ignore[arg-type]
        max_age=max_age,
        path="/",
    )
    return csrf


def _clear_auth_cookies(response: Response, settings: Settings) -> None:
    response.delete_cookie(settings.access_cookie_name, path="/")
    response.delete_cookie(settings.csrf_cookie_name, path="/")


@router.post("/login")
def login(
    payload: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    username = payload.username.strip()
    user = db.scalar(select(User).where(User.username == username, User.is_active.is_(True)))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户名或密码错误。")
    csrf = _set_auth_cookies(response, user=user, settings=settings)
    return {"user": serialize_user(user), "csrf_token": csrf}


@router.post("/demo")
def demo_login(
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    if not settings.demo_enabled:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="演示模式未开启。")
    demo_user = ensure_demo_workspace(db)
    csrf = _set_auth_cookies(response, user=demo_user, settings=settings)
    return {"user": serialize_user(demo_user), "csrf_token": csrf}


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    if not settings.allow_registration:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="当前未开放自助注册。")
    username = payload.username.strip()
    existing = db.scalar(select(User).where(User.username == username))
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="该用户名已被注册。")
    user = User(
        username=username,
        display_name=payload.display_name.strip() or username,
        password_hash=hash_password(payload.password),
        role="member",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    csrf = _set_auth_cookies(response, user=user, settings=settings)
    return {"user": serialize_user(user), "csrf_token": csrf}


@router.post("/logout", dependencies=[Depends(require_csrf)])
def logout(response: Response, settings: Settings = Depends(get_settings)) -> dict[str, Any]:
    _clear_auth_cookies(response, settings)
    return {"ok": True}


@router.get("/me")
def me(current_user: User = Depends(get_current_user)) -> dict[str, Any]:
    return {"user": serialize_user(current_user)}
