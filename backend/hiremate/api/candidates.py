"""Candidate workbench queries, detail view, AI review trigger, rescore, and human decision."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, or_, select
from sqlalchemy.orm import Session, selectinload

from ..deps import get_current_user, get_db, require_csrf
from ..models import Candidate, User
from ..schemas import (
    AIOverrideInput,
    HumanDecisionRequest,
    serialize_candidate_detail,
    serialize_candidate_summary,
)
from ..screening.decision import RESULT_PASS, RESULT_REJECT, RESULT_REVIEW
from ..services import (
    record_human_decision,
    rescore_candidate,
    resolve_user_ai_config,
    run_candidate_ai_review,
)

router = APIRouter(prefix="/candidates")


def _owned_candidate_or_404(db: Session, candidate_id: int, user: User) -> Candidate:
    candidate = db.scalar(
        select(Candidate)
        .options(selectinload(Candidate.job))
        .where(Candidate.id == candidate_id, Candidate.owner_id == user.id)
    )
    if candidate is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="候选人记录不存在。")
    return candidate


@router.get("")
def list_candidates(
    job_id: int | None = Query(default=None),
    rule_decision: str | None = Query(default=None),
    risk_level: str | None = Query(default=None),
    human_decision: str | None = Query(default=None),
    q: str | None = Query(default=None),
    sort: str = Query(default="score_desc"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    stmt = (
        select(Candidate)
        .options(selectinload(Candidate.job))
        .where(Candidate.owner_id == current_user.id)
    )
    if job_id is not None:
        stmt = stmt.where(Candidate.job_id == job_id)
    if rule_decision:
        stmt = stmt.where(Candidate.rule_decision == rule_decision)
    if risk_level:
        stmt = stmt.where(Candidate.risk_level == risk_level)
    if human_decision:
        stmt = stmt.where(Candidate.human_decision == human_decision)
    if q and q.strip():
        like = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                Candidate.candidate_name.ilike(like),
                Candidate.source_filename.ilike(like),
                Candidate.resume_text.ilike(like),
            )
        )

    if sort == "newest":
        stmt = stmt.order_by(desc(Candidate.created_at), desc(Candidate.id))
    else:
        stmt = stmt.order_by(desc(Candidate.overall_score), desc(Candidate.experience_score), desc(Candidate.id))

    items = db.scalars(stmt).all()

    # Funnel summary across the active job scope (ignoring sub-filters so tab counts stay accurate).
    scope_stmt = select(Candidate.rule_decision, Candidate.human_decision, Candidate.risk_level).where(
        Candidate.owner_id == current_user.id
    )
    if job_id is not None:
        scope_stmt = scope_stmt.where(Candidate.job_id == job_id)
    scope_rows = db.execute(scope_stmt).all()

    summary = {
        "total": len(scope_rows),
        "pass_count": sum(1 for r, _, _ in scope_rows if r == RESULT_PASS),
        "review_count": sum(1 for r, _, _ in scope_rows if r == RESULT_REVIEW),
        "reject_count": sum(1 for r, _, _ in scope_rows if r == RESULT_REJECT),
        "pending_human": sum(1 for _, h, _ in scope_rows if h == "pending"),
        "advanced": sum(1 for _, h, _ in scope_rows if h == "advance"),
        "high_risk": sum(1 for _, _, rl in scope_rows if rl == "high"),
    }
    return {
        "summary": summary,
        "items": [serialize_candidate_summary(item) for item in items],
    }


@router.get("/{candidate_id}")
def get_candidate(
    candidate_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    candidate = _owned_candidate_or_404(db, candidate_id, current_user)
    return {"candidate": serialize_candidate_detail(candidate)}


@router.post("/{candidate_id}/ai-review", dependencies=[Depends(require_csrf)])
def trigger_ai_review(
    candidate_id: int,
    payload: AIOverrideInput | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    candidate = _owned_candidate_or_404(db, candidate_id, current_user)
    override = payload.model_dump() if payload is not None else {"enabled": True}
    override["enabled"] = True
    ai_cfg = resolve_user_ai_config(db, current_user.id, override)
    updated = run_candidate_ai_review(db, candidate, ai_config=ai_cfg)
    return {"candidate": serialize_candidate_detail(updated)}


@router.post("/{candidate_id}/rescore", dependencies=[Depends(require_csrf)])
def rescore_candidate_endpoint(
    candidate_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    candidate = _owned_candidate_or_404(db, candidate_id, current_user)
    updated = rescore_candidate(db, candidate)
    return {"candidate": serialize_candidate_detail(updated)}


@router.put("/{candidate_id}/human-decision", dependencies=[Depends(require_csrf)])
def update_human_decision(
    candidate_id: int,
    payload: HumanDecisionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    candidate = _owned_candidate_or_404(db, candidate_id, current_user)
    updated = record_human_decision(
        db,
        candidate,
        reviewer=current_user,
        human_decision=payload.human_decision,
        human_note=payload.human_note,
    )
    return {"candidate": serialize_candidate_detail(updated)}


@router.delete("/{candidate_id}", dependencies=[Depends(require_csrf)])
def delete_candidate(
    candidate_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    candidate = _owned_candidate_or_404(db, candidate_id, current_user)
    db.delete(candidate)
    db.commit()
    return {"ok": True}
