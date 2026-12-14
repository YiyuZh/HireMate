"""Runtime settings for HireMate v2."""

from __future__ import annotations

import logging
import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path

logger = logging.getLogger(__name__)

_PLACEHOLDER_SECRETS = {
    "",
    "change-this-secret",
    "change-me",
    "hiremate-dev-secret-change-me",
}


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    return raw.strip().lower() not in {"0", "false", "no", "off"}


def _resolve_jwt_secret() -> str:
    raw = os.getenv("HIREMATE_JWT_SECRET", "").strip()
    if raw and raw.lower() not in _PLACEHOLDER_SECRETS and len(raw) >= 16:
        return raw
    ephemeral = secrets.token_urlsafe(48)
    logger.warning("HIREMATE_JWT_SECRET is missing or weak; using an ephemeral per-process signing key.")
    return ephemeral


@dataclass(frozen=True)
class Settings:
    app_name: str = "HireMate API"
    version: str = "2.0.0"
    db_path: str = field(default_factory=lambda: os.getenv("HIREMATE_DB_PATH", str(Path("data") / "hiremate_v2.db")))
    jwt_secret: str = field(default_factory=_resolve_jwt_secret)
    jwt_issuer: str = field(default_factory=lambda: os.getenv("HIREMATE_JWT_ISSUER", "hiremate-api"))
    access_cookie_name: str = "hm_access"
    csrf_cookie_name: str = "hm_csrf"
    access_token_hours: int = field(default_factory=lambda: int(os.getenv("HIREMATE_ACCESS_TOKEN_HOURS", "24") or 24))
    secure_cookies: bool = field(default_factory=lambda: _env_bool("HIREMATE_SECURE_COOKIES", False))
    same_site: str = field(default_factory=lambda: os.getenv("HIREMATE_COOKIE_SAMESITE", "lax").strip().lower() or "lax")
    dev_origins_raw: str = field(
        default_factory=lambda: os.getenv("HIREMATE_DEV_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
    )
    demo_enabled: bool = field(default_factory=lambda: _env_bool("HIREMATE_DEMO_ENABLED", True))
    allow_registration: bool = field(default_factory=lambda: _env_bool("HIREMATE_ALLOW_REGISTRATION", True))
    admin_username: str = field(default_factory=lambda: os.getenv("HIREMATE_ADMIN_USERNAME", "").strip())
    admin_password: str = field(default_factory=lambda: os.getenv("HIREMATE_ADMIN_PASSWORD", "").strip())
    max_upload_bytes: int = field(default_factory=lambda: int(os.getenv("HIREMATE_MAX_UPLOAD_MB", "10") or 10) * 1024 * 1024)
    max_batch_files: int = field(default_factory=lambda: int(os.getenv("HIREMATE_MAX_BATCH_FILES", "20") or 20))

    @property
    def database_url(self) -> str:
        if self.db_path == ":memory:":
            return "sqlite:///:memory:"
        path = Path(self.db_path).resolve()
        path.parent.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{path.as_posix()}"

    @property
    def dev_origins(self) -> list[str]:
        return [origin.strip() for origin in self.dev_origins_raw.split(",") if origin.strip()]
