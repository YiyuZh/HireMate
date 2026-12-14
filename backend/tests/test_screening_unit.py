"""Unit tests for HireMate v2 screening pipeline, file loader, and AI reviewer guardrails."""

from __future__ import annotations

import io
from pathlib import Path

import pytest
from docx import Document

from backend.hiremate.screening.ai_reviewer import (
    AIReviewerConfig,
    check_ai_connection,
    run_ai_review,
    validate_grounded_output,
)
from backend.hiremate.screening.loader import check_ocr_capabilities, load_resume_bytes
from backend.hiremate.screening.pipeline import screen_resume


def test_ai_reviewer_manual_first_gate_abstains_conservatively() -> None:
    output = run_ai_review(
        config=AIReviewerConfig(enabled=True, provider="mock"),
        parsed_jd={"job_title": "数据分析师"},
        parsed_resume={"name": "候选人A"},
        scores={"overall": {"score": 3, "reason": ""}},
        risk={"level": "medium", "points": []},
        decision={"result": "建议人工复核", "reasons": []},
        evidence_trace=[],
        parse_quality="weak",
        can_evaluate=True,
    )
    assert output["recommended_action"] == "manual_review"
    assert output["recommended_action_detail"]["support_status"] == "missing_evidence"
    assert output["recommended_action_detail"]["needs_manual_check"] is True
    assert output["score_suggestions"] == []
    assert "manual_first" in output["abstain_reasons"]
    assert "weak_text" in output["abstain_reasons"]


def test_ai_reviewer_rejects_fabricated_ids_and_downgrades_contradicted_action() -> None:
    validated = validate_grounded_output(
        {
            "provider": "mock",
            "model": "mock-reviewer",
            "review_summary": "建议直接推进。",
            "recommended_action": "proceed",
            "recommended_action_detail": {
                "reason": "存在支持与反证。",
                "support_status": "supported",
                "supporting_evidence_ids": ["ev_1"],
                "opposing_evidence_ids": ["ev_2"],
                "grounded_confidence": 0.85,
                "needs_manual_check": False,
            },
            "score_suggestions": [
                {
                    "dimension": "experience",
                    "suggested_delta": 1,
                    "reason": "编造的引用",
                    "support_status": "supported",
                    "supporting_evidence_ids": ["ev_nonexistent"],
                    "opposing_evidence_ids": [],
                    "needs_manual_check": False,
                }
            ],
            "extra_questions": ["请核验核心项目指标。"],
        },
        evidence_trace=[
            {"evidence_id": "ev_1", "text": "主导需求分析与 PRD 输出"},
            {"evidence_id": "ev_2", "text": "未体现量化结果"},
        ],
    )
    assert validated["recommended_action"] == "manual_review"
    assert validated["recommended_action_detail"]["support_status"] == "contradicted"
    assert validated["recommended_action_detail"]["needs_manual_check"] is True
    assert validated["score_suggestions"][0]["suggested_delta"] == 0
    assert validated["score_suggestions"][0]["support_status"] == "missing_evidence"
    assert "counter_evidence_present" in validated["abstain_reasons"]
    assert "ungrounded_score_suggestion" in validated["abstain_reasons"]


def test_ai_reviewer_mock_proceeds_with_grounded_evidence() -> None:
    import json

    cases = json.loads((Path(__file__).resolve().parent / "fixtures" / "cases.json").read_text(encoding="utf-8"))
    result = screen_resume(
        jd_text=cases["jds"]["ai_pm"],
        resume_text=cases["resumes"]["strong_ai_pm"],
        ai_config=AIReviewerConfig(enabled=True, provider="mock"),
    )
    assert result["decision"]["result"] == "推荐进入下一轮"
    assert result["ai_review"]["status"] == "ok"
    assert result["ai_review"]["recommended_action"] == "proceed"
    assert result["ai_review"]["recommended_action_detail"]["supporting_evidence_ids"]
    assert check_ai_connection(AIReviewerConfig(enabled=True, provider="mock"))["ok"] is True


def test_resume_loader_txt_docx_and_unsupported() -> None:
    sample_text = (Path(__file__).resolve().parents[2] / "data" / "resume_samples" / "resume_01.txt").read_text(encoding="utf-8")
    txt_res = load_resume_bytes("candidate.txt", sample_text.encode("utf-8"))
    assert txt_res.quality == "ok"
    assert txt_res.method == "text"
    assert txt_res.can_evaluate is True

    buf = io.BytesIO()
    doc = Document()
    for line in sample_text.splitlines():
        if line.strip():
            doc.add_paragraph(line)
    doc.save(buf)
    docx_res = load_resume_bytes("candidate.docx", buf.getvalue())
    assert docx_res.quality == "ok"
    assert docx_res.file_type == "docx"
    assert "华东师范大学" in docx_res.text

    with pytest.raises(ValueError):
        load_resume_bytes("malware.exe", b"nope")

    caps = check_ocr_capabilities()
    assert "image_ocr_available" in caps and "pdf_ocr_available" in caps
