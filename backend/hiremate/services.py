"""Business services for jobs, screening persistence, AI review, and human decisions."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import AISetting, Candidate, Job, User, utcnow
from .screening.ai_reviewer import AIReviewerConfig, run_ai_review
from .screening.decision import RESULT_PASS, RESULT_REJECT, RESULT_REVIEW
from .screening.jd_parser import parse_jd
from .screening.pipeline import screen_resume
from .screening.profiles import resolve_config


def build_job_stats_map(db: Session, owner_id: int) -> dict[int, dict[str, int]]:
    rows = db.execute(
        select(Candidate.job_id, Candidate.rule_decision, Candidate.human_decision).where(Candidate.owner_id == owner_id)
    ).all()
    stats: dict[int, dict[str, int]] = {}
    for job_id, rule_decision, human_decision in rows:
        bucket = stats.setdefault(
            job_id,
            {
                "total": 0,
                "pass_count": 0,
                "review_count": 0,
                "reject_count": 0,
                "pending_human": 0,
                "advanced": 0,
            },
        )
        bucket["total"] += 1
        if rule_decision == RESULT_PASS:
            bucket["pass_count"] += 1
        elif rule_decision == RESULT_REVIEW:
            bucket["review_count"] += 1
        elif rule_decision == RESULT_REJECT:
            bucket["reject_count"] += 1
        if human_decision == "pending":
            bucket["pending_human"] += 1
        elif human_decision == "advance":
            bucket["advanced"] += 1
    return stats


def resolve_user_ai_config(
    db: Session,
    user_id: int,
    override: dict[str, Any] | None = None,
) -> AIReviewerConfig:
    saved = db.scalar(select(AISetting).where(AISetting.user_id == user_id))
    base_enabled = bool(saved.enabled) if saved else False
    base_provider = saved.provider if saved else "deepseek"
    base_model = saved.model if saved else ""
    base_api_base = saved.api_base if saved else ""

    if override:
        enabled = bool(override.get("enabled", base_enabled))
        provider = str(override.get("provider") or base_provider)
        model = str(override.get("model") or base_model)
        api_base = str(override.get("api_base") or base_api_base)
        api_key = str(override.get("api_key") or "")
        return AIReviewerConfig(
            enabled=enabled,
            provider=provider,
            model=model,
            api_base=api_base,
            api_key=api_key,
        )

    return AIReviewerConfig(
        enabled=base_enabled,
        provider=base_provider,
        model=base_model,
        api_base=base_api_base,
    )


def create_job(
    db: Session,
    *,
    owner_id: int,
    title: str,
    department: str,
    raw_jd: str,
    scoring_overrides: dict[str, Any] | None = None,
) -> Job:
    parsed = parse_jd(raw_jd)
    overrides = {k: v for k, v in (scoring_overrides or {}).items() if v is not None}
    resolved = resolve_config(parsed, overrides)
    job = Job(
        owner_id=owner_id,
        title=title.strip() or parsed.get("job_title") or "未命名岗位",
        department=department.strip(),
        raw_jd=raw_jd.strip(),
        parsed_jd_json=parsed,
        profile_key=resolved.profile.key,
        scoring_overrides_json=overrides,
        status="open",
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


def update_job(
    db: Session,
    job: Job,
    *,
    title: str | None = None,
    department: str | None = None,
    raw_jd: str | None = None,
    status: str | None = None,
    scoring_overrides: dict[str, Any] | None = None,
    rescore_candidates: bool = False,
) -> Job:
    if title is not None:
        job.title = title.strip()
    if department is not None:
        job.department = department.strip()
    if raw_jd is not None:
        job.raw_jd = raw_jd.strip()
        job.parsed_jd_json = parse_jd(job.raw_jd)
    if status is not None:
        job.status = status
    if scoring_overrides is not None:
        job.scoring_overrides_json = {k: v for k, v in scoring_overrides.items() if v is not None}

    resolved = resolve_config(job.parsed_jd_json or {}, job.scoring_overrides_json or {})
    job.profile_key = resolved.profile.key
    job.updated_at = utcnow()
    db.add(job)
    db.commit()
    db.refresh(job)

    if rescore_candidates:
        candidates = db.scalars(select(Candidate).where(Candidate.job_id == job.id)).all()
        for candidate in candidates:
            rescore_candidate(db, candidate, job=job, commit=False)
        db.commit()

    return job


def _derive_candidate_name(explicit_name: str, parsed_resume: dict[str, Any], source_filename: str) -> str:
    if explicit_name.strip():
        return explicit_name.strip()[:120]
    parsed_name = str(parsed_resume.get("name") or "").strip()
    if parsed_name:
        return parsed_name[:120]
    if source_filename.strip():
        stem = Path(source_filename).stem.strip()
        if stem:
            return stem[:120]
    return "未命名候选人"


def evaluate_and_save_candidate(
    db: Session,
    *,
    job: Job,
    owner_id: int,
    resume_text: str,
    candidate_name: str = "",
    source_filename: str = "",
    file_type: str = "text",
    parse_method: str = "text",
    parse_quality: str = "ok",
    parse_message: str = "文本导入成功。",
    can_evaluate: bool = True,
    ai_config: AIReviewerConfig | None = None,
    commit: bool = True,
) -> Candidate:
    outcome = screen_resume(
        jd_text=job.raw_jd,
        resume_text=resume_text,
        scoring_overrides=job.scoring_overrides_json or {},
        ai_config=ai_config,
        parse_quality=parse_quality,
        can_evaluate=can_evaluate,
    )
    scores = outcome["scores"]
    values = outcome["score_values"]
    name = _derive_candidate_name(candidate_name, outcome["parsed_resume"], source_filename)

    candidate = Candidate(
        job_id=job.id,
        owner_id=owner_id,
        candidate_name=name,
        source_filename=source_filename,
        file_type=file_type,
        parse_method=parse_method,
        parse_quality=parse_quality,
        parse_message=parse_message,
        resume_text=resume_text,
        parsed_resume_json=outcome["parsed_resume"],
        overall_score=values["overall"],
        education_score=values["education"],
        experience_score=values["experience"],
        skills_score=values["skills"],
        expression_score=values["expression"],
        scores_json=scores,
        risk_level=outcome["risk"]["level"],
        risk_json=outcome["risk"],
        rule_decision=outcome["decision"]["result"],
        decision_json=outcome["decision"],
        interview_json=outcome["interview"],
        evidence_json=outcome["evidence"],
        ai_review_json=outcome["ai_review"],
        human_decision="pending",
    )
    db.add(candidate)
    if commit:
        db.commit()
        db.refresh(candidate)
    return candidate


def rescore_candidate(
    db: Session,
    candidate: Candidate,
    *,
    job: Job | None = None,
    commit: bool = True,
) -> Candidate:
    target_job = job or candidate.job
    outcome = screen_resume(
        jd_text=target_job.raw_jd,
        resume_text=candidate.resume_text,
        scoring_overrides=target_job.scoring_overrides_json or {},
        ai_config=AIReviewerConfig(enabled=False),
        parse_quality=candidate.parse_quality,
        can_evaluate=candidate.parse_method != "failed",
    )
    values = outcome["score_values"]
    candidate.parsed_resume_json = outcome["parsed_resume"]
    candidate.overall_score = values["overall"]
    candidate.education_score = values["education"]
    candidate.experience_score = values["experience"]
    candidate.skills_score = values["skills"]
    candidate.expression_score = values["expression"]
    candidate.scores_json = outcome["scores"]
    candidate.risk_level = outcome["risk"]["level"]
    candidate.risk_json = outcome["risk"]
    candidate.rule_decision = outcome["decision"]["result"]
    candidate.decision_json = outcome["decision"]
    candidate.interview_json = outcome["interview"]
    candidate.evidence_json = outcome["evidence"]
    candidate.updated_at = utcnow()
    db.add(candidate)
    if commit:
        db.commit()
        db.refresh(candidate)
    return candidate


def run_candidate_ai_review(
    db: Session,
    candidate: Candidate,
    *,
    ai_config: AIReviewerConfig,
) -> Candidate:
    review = run_ai_review(
        config=ai_config,
        parsed_jd=candidate.job.parsed_jd_json or {},
        parsed_resume=candidate.parsed_resume_json or {},
        scores=candidate.scores_json or {},
        risk=candidate.risk_json or {},
        decision=candidate.decision_json or {},
        evidence_trace=candidate.evidence_json or [],
        parse_quality=candidate.parse_quality,
        can_evaluate=candidate.parse_method != "failed",
    )
    candidate.ai_review_json = review
    candidate.updated_at = utcnow()
    db.add(candidate)
    db.commit()
    db.refresh(candidate)
    return candidate


def record_human_decision(
    db: Session,
    candidate: Candidate,
    *,
    reviewer: User,
    human_decision: str,
    human_note: str,
) -> Candidate:
    candidate.human_decision = human_decision
    candidate.human_note = human_note.strip()
    candidate.human_reviewed_by = reviewer.display_name or reviewer.username
    candidate.human_reviewed_at = utcnow() if human_decision != "pending" else None
    candidate.updated_at = utcnow()
    db.add(candidate)
    db.commit()
    db.refresh(candidate)
    return candidate
