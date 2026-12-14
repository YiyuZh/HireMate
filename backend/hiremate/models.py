"""SQLAlchemy 2.0 ORM models for HireMate v2."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="member")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    jobs: Mapped[list[Job]] = relationship(back_populates="owner", cascade="all, delete-orphan")
    ai_setting: Mapped[AISetting | None] = relationship(back_populates="user", uselist=False, cascade="all, delete-orphan")


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    department: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    raw_jd: Mapped[str] = mapped_column(Text, nullable=False)
    parsed_jd_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    profile_key: Mapped[str] = mapped_column(String(40), nullable=False, default="default")
    scoring_overrides_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="open")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    owner: Mapped[User] = relationship(back_populates="jobs")
    candidates: Mapped[list[Candidate]] = relationship(back_populates="job", cascade="all, delete-orphan")


class Candidate(Base):
    __tablename__ = "candidates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), index=True, nullable=False)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    candidate_name: Mapped[str] = mapped_column(String(120), nullable=False, default="未命名候选人")
    source_filename: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    file_type: Mapped[str] = mapped_column(String(20), nullable=False, default="text")
    parse_method: Mapped[str] = mapped_column(String(20), nullable=False, default="text")
    parse_quality: Mapped[str] = mapped_column(String(20), nullable=False, default="ok")
    parse_message: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    resume_text: Mapped[str] = mapped_column(Text, nullable=False)
    parsed_resume_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)

    overall_score: Mapped[int] = mapped_column(Integer, index=True, nullable=False, default=1)
    education_score: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    experience_score: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    skills_score: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    expression_score: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    scores_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)

    risk_level: Mapped[str] = mapped_column(String(20), index=True, nullable=False, default="medium")
    risk_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)

    rule_decision: Mapped[str] = mapped_column(String(40), index=True, nullable=False, default="建议人工复核")
    decision_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    interview_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    evidence_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    ai_review_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)

    human_decision: Mapped[str] = mapped_column(String(30), index=True, nullable=False, default="pending")
    human_note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    human_reviewed_by: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    human_reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    job: Mapped[Job] = relationship(back_populates="candidates")


class AISetting(Base):
    __tablename__ = "ai_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    provider: Mapped[str] = mapped_column(String(40), nullable=False, default="deepseek")
    model: Mapped[str] = mapped_column(String(100), nullable=False, default="deepseek-chat")
    api_base: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    user: Mapped[User] = relationship(back_populates="ai_setting")
