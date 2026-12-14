"""Verify behavioral parity between HireMate v2 screening rules and the 82 legacy golden cases."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from backend.hiremate.screening.decision import build_decision
from backend.hiremate.screening.interview import build_interview_plan
from backend.hiremate.screening.jd_parser import parse_jd
from backend.hiremate.screening.profiles import BASE_DIMENSIONS, resolve_config
from backend.hiremate.screening.resume_parser import parse_resume
from backend.hiremate.screening.risk import analyze_risk
from backend.hiremate.screening.scorer import score_candidate

FIXTURES = Path(__file__).resolve().parent / "fixtures"
CASES = json.loads((FIXTURES / "cases.json").read_text(encoding="utf-8"))
GOLDEN = json.loads((FIXTURES / "legacy_golden.json").read_text(encoding="utf-8"))

_LEGACY_WEIGHT_MAP = {
    "教育背景匹配度": "education",
    "相关经历匹配度": "experience",
    "技能匹配度": "skills",
    "表达完整度": "expression",
}


def _translate_legacy_config(raw: dict[str, Any] | None) -> dict[str, Any] | None:
    if not raw:
        return None
    out: dict[str, Any] = {}
    if raw.get("role_template"):
        out["profile"] = raw["role_template"]
    if isinstance(raw.get("weights"), dict):
        out["weights"] = {_LEGACY_WEIGHT_MAP.get(k, k): v for k, v in raw["weights"].items()}
    if isinstance(raw.get("screening_thresholds"), dict):
        out["thresholds"] = dict(raw["screening_thresholds"])
    if isinstance(raw.get("hard_thresholds"), dict):
        out["hard_gates"] = dict(raw["hard_thresholds"])
    return out


@pytest.mark.parametrize(
    "expected",
    GOLDEN,
    ids=[f"{item['jd']}__{item['resume']}__{item['config'] or 'default'}" for item in GOLDEN],
)
def test_legacy_golden_parity(expected: dict[str, Any]) -> None:
    jd_text = CASES["jds"][expected["jd"]]
    resume_text = CASES["resumes"][expected["resume"]]
    overrides = _translate_legacy_config(CASES["configs"][expected["config"]]) if expected["config"] else None

    parsed_jd = parse_jd(jd_text)
    config = resolve_config(parsed_jd, overrides)
    parsed_resume = parse_resume(resume_text)
    details = score_candidate(parsed_jd, parsed_resume, config)
    risk = analyze_risk(parsed_resume, scores_input=details, resume_text=resume_text)
    decision = build_decision(
        details,
        risk_level=risk["level"],
        risk_points=risk["points"],
        config=config,
    )
    plan = build_interview_plan(
        parsed_jd=parsed_jd,
        parsed_resume=parsed_resume,
        scores_input=details,
        risk_result=risk,
        screening_result=decision["result"],
    )

    assert parsed_jd == expected["parsed_jd"]
    assert {
        "name": parsed_resume["name"],
        "education": parsed_resume["education"],
        "degree": parsed_resume["degree"],
        "major": parsed_resume["major"],
        "graduation_date": parsed_resume["graduation_date"],
        "skills": parsed_resume["skills"],
        "awards": parsed_resume["awards"],
        "languages": parsed_resume["languages"],
        "internships": [f["raw_text"] for f in parsed_resume["internships"]],
        "projects": [f["raw_text"] for f in parsed_resume["projects"]],
    } == expected["parsed_resume"]

    for dim, exp_detail in expected["scores"].items():
        actual = details[dim]
        assert actual["score"] == exp_detail["score"], f"{dim} score mismatch"
        if dim in BASE_DIMENSIONS:
            assert actual["reason"] == exp_detail["reason"], f"{dim} reason mismatch"
            for line in exp_detail["evidence"]:
                assert line in actual["evidence"], f"{dim} missing evidence line: {line}"
        else:
            # When a hard gate capped overall from >=4 down to 3, v2 fixes legacy's stale "较高" reason.
            if actual["score"] <= 3 and "较高" in exp_detail["reason"]:
                assert actual["reason"] == "综合匹配度中等，建议人工复核后决策。"
            else:
                assert actual["reason"] == exp_detail["reason"], "overall reason mismatch"
            for line in exp_detail["evidence"]:
                if line.startswith(("前四项分数：", "优势维度：")):
                    continue
                assert line in actual["evidence"], f"overall missing evidence line: {line}"
        if "experience_pattern" in exp_detail:
            assert (actual.get("meta") or {}).get("experience_pattern") == exp_detail["experience_pattern"]

    assert risk == expected["risk"]
    assert {"result": decision["result"], "reasons": decision["reasons"]} == expected["decision"]
    assert plan == expected["interview"]
