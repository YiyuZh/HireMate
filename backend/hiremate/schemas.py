"""Pydantic request schemas and API response serializers for HireMate v2."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from .models import AISetting, Candidate, Job, User
from .screening.profiles import resolve_config


# --- Auth ---

class LoginRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=64)
    password: str = Field(..., min_length=4, max_length=128)


class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=64, pattern=r"^[A-Za-z0-9_.-]+$")
    password: str = Field(..., min_length=6, max_length=128)
    display_name: str = Field(default="", max_length=100)


# --- Jobs ---

class ScoringOverridesInput(BaseModel):
    profile: str | None = None
    weights: dict[str, float] | None = None
    thresholds: dict[str, int] | None = None
    hard_gates: dict[str, bool] | None = None
    risk_focus: list[str] | None = None


class JobCreateRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=160)
    department: str = Field(default="", max_length=100)
    raw_jd: str = Field(..., min_length=10, max_length=20000)
    scoring_overrides: ScoringOverridesInput | None = None


class JobUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=160)
    department: str | None = Field(default=None, max_length=100)
    raw_jd: str | None = Field(default=None, min_length=10, max_length=20000)
    status: Literal["open", "archived"] | None = None
    scoring_overrides: ScoringOverridesInput | None = None
    rescore_candidates: bool = False


# --- Screening & Human Review ---

class AIOverrideInput(BaseModel):
    enabled: bool = False
    provider: str = "deepseek"
    model: str = ""
    api_base: str = ""
    api_key: str = ""


class ScreenTextRequest(BaseModel):
    resume_text: str = Field(..., min_length=5, max_length=50000)
    candidate_name: str = Field(default="", max_length=120)
    ai: AIOverrideInput | None = None


class HumanDecisionRequest(BaseModel):
    human_decision: Literal["pending", "advance", "hold", "reject"]
    human_note: str = Field(default="", max_length=4000)


class AISettingsUpdateRequest(BaseModel):
    enabled: bool = False
    provider: Literal["deepseek", "openai", "openai_compatible", "mock"] = "deepseek"
    model: str = Field(default="", max_length=100)
    api_base: str = Field(default="", max_length=255)


class AITestConnectionRequest(BaseModel):
    provider: Literal["deepseek", "openai", "openai_compatible", "mock"] = "deepseek"
    model: str = Field(default="", max_length=100)
    api_base: str = Field(default="", max_length=255)
    api_key: str = Field(default="", max_length=255)


# --- Serializers ---

def _iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    return dt.isoformat()


def serialize_user(user: User) -> dict[str, Any]:
    return {
        "id": user.id,
        "username": user.username,
        "display_name": user.display_name or user.username,
        "role": user.role,
        "created_at": _iso(user.created_at),
    }


def serialize_job(job: Job, stats: dict[str, int] | None = None) -> dict[str, Any]:
    resolved = resolve_config(job.parsed_jd_json or {}, job.scoring_overrides_json or {})
    return {
        "id": job.id,
        "title": job.title,
        "department": job.department,
        "raw_jd": job.raw_jd,
        "parsed_jd": job.parsed_jd_json or {},
        "profile_key": resolved.profile.key,
        "profile_name": resolved.profile.name,
        "scoring_overrides": job.scoring_overrides_json or {},
        "resolved_scoring_config": resolved.to_public(),
        "status": job.status,
        "stats": stats or {
            "total": 0,
            "pass_count": 0,
            "review_count": 0,
            "reject_count": 0,
            "pending_human": 0,
            "advanced": 0,
        },
        "created_at": _iso(job.created_at),
        "updated_at": _iso(job.updated_at),
    }


def serialize_candidate_summary(candidate: Candidate, job_title: str | None = None) -> dict[str, Any]:
    ai = candidate.ai_review_json or {}
    return {
        "id": candidate.id,
        "job_id": candidate.job_id,
        "job_title": job_title if job_title is not None else (candidate.job.title if candidate.job else ""),
        "candidate_name": candidate.candidate_name,
        "source_filename": candidate.source_filename,
        "file_type": candidate.file_type,
        "parse_method": candidate.parse_method,
        "parse_quality": candidate.parse_quality,
        "scores": {
            "education": candidate.education_score,
            "experience": candidate.experience_score,
            "skills": candidate.skills_score,
            "expression": candidate.expression_score,
            "overall": candidate.overall_score,
        },
        "risk_level": candidate.risk_level,
        "rule_decision": candidate.rule_decision,
        "top_reasons": (candidate.decision_json or {}).get("reasons", [])[:2],
        "ai_status": ai.get("status", "disabled"),
        "ai_recommended_action": ai.get("recommended_action") if ai.get("enabled") else None,
        "human_decision": candidate.human_decision,
        "human_note": candidate.human_note,
        "human_reviewed_by": candidate.human_reviewed_by,
        "human_reviewed_at": _iso(candidate.human_reviewed_at),
        "created_at": _iso(candidate.created_at),
        "updated_at": _iso(candidate.updated_at),
    }


def serialize_candidate_detail(candidate: Candidate, job_title: str | None = None) -> dict[str, Any]:
    summary = serialize_candidate_summary(candidate, job_title=job_title)
    summary.update(
        {
            "parse_message": candidate.parse_message,
            "resume_text": candidate.resume_text,
            "parsed_resume": candidate.parsed_resume_json or {},
            "score_details": candidate.scores_json or {},
            "risk": candidate.risk_json or {},
            "decision": candidate.decision_json or {},
            "interview": candidate.interview_json or {},
            "evidence": candidate.evidence_json or [],
            "ai_review": candidate.ai_review_json or {},
        }
    )
    return summary


def serialize_ai_setting(setting: AISetting | None) -> dict[str, Any]:
    if setting is None:
        return {
            "enabled": False,
            "provider": "deepseek",
            "model": "deepseek-chat",
            "api_base": "",
        }
    return {
        "enabled": setting.enabled,
        "provider": setting.provider,
        "model": setting.model,
        "api_base": setting.api_base,
    }
