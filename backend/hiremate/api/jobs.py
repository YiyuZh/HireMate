"""Job CRUD, single/batch resume screening, and CSV shortlist export endpoints."""

from __future__ import annotations

import csv
import io
from typing import Any
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from ..config import Settings
from ..deps import get_current_user, get_db, get_settings, require_csrf
from ..models import Candidate, Job, User
from ..schemas import (
    JobCreateRequest,
    JobUpdateRequest,
    ScreenTextRequest,
    serialize_candidate_detail,
    serialize_candidate_summary,
    serialize_job,
)
from ..screening.loader import load_resume_bytes
from ..services import (
    build_job_stats_map,
    create_job,
    evaluate_and_save_candidate,
    resolve_user_ai_config,
    update_job,
)

router = APIRouter(prefix="/jobs")


def _owned_job_or_404(db: Session, job_id: int, user: User) -> Job:
    job = db.scalar(select(Job).where(Job.id == job_id, Job.owner_id == user.id))
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="岗位不存在。")
    return job


@router.get("")
def list_jobs(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    jobs = db.scalars(
        select(Job).where(Job.owner_id == current_user.id).order_by(desc(Job.updated_at), desc(Job.id))
    ).all()
    stats_map = build_job_stats_map(db, current_user.id)
    return {"items": [serialize_job(job, stats_map.get(job.id)) for job in jobs]}


@router.post("", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_csrf)])
def create_job_endpoint(
    payload: JobCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    overrides = payload.scoring_overrides.model_dump(exclude_none=True) if payload.scoring_overrides else None
    job = create_job(
        db,
        owner_id=current_user.id,
        title=payload.title,
        department=payload.department,
        raw_jd=payload.raw_jd,
        scoring_overrides=overrides,
    )
    return {"job": serialize_job(job)}


@router.get("/{job_id}")
def get_job_endpoint(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    job = _owned_job_or_404(db, job_id, current_user)
    stats = build_job_stats_map(db, current_user.id).get(job.id)
    return {"job": serialize_job(job, stats)}


@router.put("/{job_id}", dependencies=[Depends(require_csrf)])
def update_job_endpoint(
    job_id: int,
    payload: JobUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    job = _owned_job_or_404(db, job_id, current_user)
    overrides = payload.scoring_overrides.model_dump(exclude_none=True) if payload.scoring_overrides is not None else None
    updated = update_job(
        db,
        job,
        title=payload.title,
        department=payload.department,
        raw_jd=payload.raw_jd,
        status=payload.status,
        scoring_overrides=overrides,
        rescore_candidates=payload.rescore_candidates,
    )
    stats = build_job_stats_map(db, current_user.id).get(updated.id)
    return {"job": serialize_job(updated, stats)}


@router.delete("/{job_id}", dependencies=[Depends(require_csrf)])
def delete_job_endpoint(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    job = _owned_job_or_404(db, job_id, current_user)
    db.delete(job)
    db.commit()
    return {"ok": True}


@router.post("/{job_id}/screen/text", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_csrf)])
def screen_text_endpoint(
    job_id: int,
    payload: ScreenTextRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    job = _owned_job_or_404(db, job_id, current_user)
    ai_cfg = resolve_user_ai_config(
        db,
        current_user.id,
        payload.ai.model_dump() if payload.ai is not None else None,
    )
    candidate = evaluate_and_save_candidate(
        db,
        job=job,
        owner_id=current_user.id,
        resume_text=payload.resume_text,
        candidate_name=payload.candidate_name,
        file_type="text",
        parse_method="text",
        parse_quality="ok" if len(payload.resume_text.strip()) >= 60 else "weak",
        parse_message="手动粘贴文本导入成功。",
        ai_config=ai_cfg,
    )
    return {"candidate": serialize_candidate_detail(candidate, job_title=job.title)}


@router.post("/{job_id}/screen/files", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_csrf)])
async def screen_files_endpoint(
    job_id: int,
    files: list[UploadFile] = File(...),
    enable_ai_review: bool = Form(False),
    ai_provider: str = Form(""),
    ai_model: str = Form(""),
    ai_api_base: str = Form(""),
    ai_api_key: str = Form(""),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    job = _owned_job_or_404(db, job_id, current_user)
    if not files:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="请至少上传一份简历文件。")
    if len(files) > settings.max_batch_files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"单次最多上传 {settings.max_batch_files} 份简历。",
        )

    ai_override = (
        {
            "enabled": enable_ai_review,
            "provider": ai_provider,
            "model": ai_model,
            "api_base": ai_api_base,
            "api_key": ai_api_key,
        }
        if enable_ai_review or ai_provider or ai_model or ai_api_base or ai_api_key
        else None
    )
    ai_cfg = resolve_user_ai_config(db, current_user.id, ai_override)

    succeeded: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []

    for upload in files:
        filename = upload.filename or "untitled.txt"
        raw = await upload.read()
        if len(raw) > settings.max_upload_bytes:
            errors.append({"filename": filename, "error": f"文件大小超过上限（{settings.max_upload_bytes // (1024 * 1024)}MB）。"})
            continue
        try:
            loaded = load_resume_bytes(filename, raw)
            candidate = evaluate_and_save_candidate(
                db,
                job=job,
                owner_id=current_user.id,
                resume_text=loaded.text,
                source_filename=filename,
                file_type=loaded.file_type,
                parse_method=loaded.method,
                parse_quality=loaded.quality,
                parse_message=loaded.message,
                can_evaluate=loaded.can_evaluate,
                ai_config=ai_cfg,
            )
            succeeded.append(serialize_candidate_summary(candidate, job_title=job.title))
        except Exception as exc:
            errors.append({"filename": filename, "error": str(exc)})

    return {
        "job_id": job.id,
        "processed_count": len(succeeded),
        "error_count": len(errors),
        "items": succeeded,
        "errors": errors,
    }


@router.get("/{job_id}/export.csv")
def export_job_csv(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    job = _owned_job_or_404(db, job_id, current_user)
    candidates = db.scalars(
        select(Candidate)
        .where(Candidate.job_id == job.id, Candidate.owner_id == current_user.id)
        .order_by(desc(Candidate.overall_score), desc(Candidate.id))
    ).all()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "候选人",
            "岗位",
            "规则结论",
            "人工终审",
            "风险等级",
            "综合推荐度",
            "教育背景",
            "相关经历",
            "技能匹配",
            "表达完整度",
            "解析方式",
            "核心结论依据",
            "人工备注",
        ]
    )
    human_labels = {"pending": "待终审", "advance": "推进面试", "hold": "暂缓观察", "reject": "确认淘汰"}
    for c in candidates:
        reasons = "；".join((c.decision_json or {}).get("reasons", [])[:2])
        writer.writerow(
            [
                c.candidate_name,
                job.title,
                c.rule_decision,
                human_labels.get(c.human_decision, c.human_decision),
                c.risk_level,
                c.overall_score,
                c.education_score,
                c.experience_score,
                c.skills_score,
                c.expression_score,
                c.parse_method,
                reasons,
                c.human_note,
            ]
        )

    csv_bytes = ("\ufeff" + buf.getvalue()).encode("utf-8")
    encoded_name = quote(f"{job.title}_候选人初筛表.csv")
    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{encoded_name}"},
    )
