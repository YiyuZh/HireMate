"""End-to-end HireMate v2 screening pipeline."""

from __future__ import annotations

from typing import Any

from .ai_reviewer import AIReviewerConfig, run_ai_review
from .decision import build_decision
from .evidence import collect_evidence
from .interview import build_interview_plan
from .jd_parser import parse_jd
from .profiles import resolve_config
from .resume_parser import parse_resume
from .risk import analyze_risk
from .scorer import score_candidate, score_values


def screen_resume(
    *,
    jd_text: str,
    resume_text: str,
    scoring_overrides: dict[str, Any] | None = None,
    ai_config: AIReviewerConfig | None = None,
    parse_quality: str = "ok",
    can_evaluate: bool = True,
) -> dict[str, Any]:
    """Run the full rule screening pipeline + optional grounded AI review."""
    parsed_jd = parse_jd(jd_text)
    config = resolve_config(parsed_jd, scoring_overrides)
    parsed_resume = parse_resume(resume_text)
    scores = score_candidate(parsed_jd, parsed_resume, config)
    values = score_values(scores)
    risk = analyze_risk(parsed_resume, scores_input=scores, resume_text=resume_text)
    decision = build_decision(
        scores,
        risk_level=risk["level"],
        risk_points=risk["points"],
        config=config,
    )
    interview = build_interview_plan(
        parsed_jd=parsed_jd,
        parsed_resume=parsed_resume,
        scores_input=scores,
        risk_result=risk,
        screening_result=decision["result"],
    )
    evidence = collect_evidence(parsed_resume, parsed_jd, config.profile)
    ai_review = run_ai_review(
        config=ai_config or AIReviewerConfig(enabled=False),
        parsed_jd=parsed_jd,
        parsed_resume=parsed_resume,
        scores=scores,
        risk=risk,
        decision=decision,
        evidence_trace=evidence,
        parse_quality=parse_quality,
        can_evaluate=can_evaluate,
    )

    return {
        "parsed_jd": parsed_jd,
        "parsed_resume": parsed_resume,
        "scoring_config": config.to_public(),
        "scores": scores,
        "score_values": values,
        "risk": risk,
        "decision": decision,
        "interview": interview,
        "evidence": evidence,
        "ai_review": ai_review,
    }
