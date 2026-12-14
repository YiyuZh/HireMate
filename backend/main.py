"""ASGI entrypoint for HireMate v2."""

from __future__ import annotations

from backend.hiremate.app import create_app

app = create_app()
