"""Run the legacy HireMate rule pipeline over fixture cases and write golden output.

Usage: python make_golden.py <legacy_root> <cases.json> <out.json>

The legacy root is a copy of the old repository's `src/` package (parent dir).
Its resume parser is patched first: on main, `_build_evidence_fragment` contains
a misplaced block that raises UnboundLocalError for every experience line.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

legacy_root = Path(sys.argv[1]).resolve()
cases_path = Path(sys.argv[2]).resolve()
out_path = Path(sys.argv[3]).resolve()

parser_path = legacy_root / "src" / "resume_parser.py"
source = parser_path.read_text(encoding="utf-8")
broken = re.search(
    r"(def _build_evidence_fragment\(raw_text: str\) -> dict\[str, Any\]:\n    \"\"\"[^\n]*\"\"\"\n)(    if not education:.*?\n)(    return \{\n        \"raw_text\")",
    source,
    flags=re.S,
)
if broken:
    source = source[: broken.start(2)] + source[broken.end(2):]
    parser_path.write_text(source, encoding="utf-8")
    print("patched legacy resume_parser._build_evidence_fragment")

os.environ.pop("HIREMATE_RAG_ENABLE", None)
sys.path.insert(0, str(legacy_root))

from src import scorer  # noqa: E402
from src.interviewer import build_interview_plan  # noqa: E402
from src.jd_parser import parse_jd  # noqa: E402
from src.resume_parser import parse_resume  # noqa: E402
from src.risk_analyzer import analyze_risk  # noqa: E402
from src.screener import build_screening_decision  # noqa: E402

# Keep the pure rule evidence: the legacy pool re-ranking only replaced display text.
scorer._apply_pool_evidence = lambda details, parsed_jd, parsed_resume: details
scorer.hydrate_representative_evidence = lambda details: details

DIM_KEYS = {
    "教育背景匹配度": "education",
    "相关经历匹配度": "experience",
    "技能匹配度": "skills",
    "表达完整度": "expression",
    "综合推荐度": "overall",
}

cases = json.loads(cases_path.read_text(encoding="utf-8"))


def run(jd_id: str, resume_id: str, config_id: str | None) -> dict:
    jd_text = cases["jds"][jd_id]
    resume_text = cases["resumes"][resume_id]
    parsed_jd = parse_jd(jd_text)
    config = cases["configs"][config_id] if config_id else None
    if config:
        parsed_jd["scoring_config"] = json.loads(json.dumps(config))
    parsed_resume = parse_resume(resume_text)
    details = scorer.score_candidate(parsed_jd, parsed_resume)
    risk = analyze_risk(resume_data=parsed_resume, scores_input=details, resume_text=resume_text)
    decision = build_screening_decision(
        scores_input=details,
        risk_level=risk.get("risk_level"),
        risks=risk.get("risk_points", []),
        scoring_config=parsed_jd.get("scoring_config") if isinstance(parsed_jd.get("scoring_config"), dict) else {},
    )
    plan = build_interview_plan(
        parsed_jd=parsed_jd,
        parsed_resume=parsed_resume,
        scores_input=details,
        risk_result=risk,
        screening_result=decision["screening_result"],
    )
    scores = {}
    for label, key in DIM_KEYS.items():
        detail = details[label]
        scores[key] = {
            "score": detail["score"],
            "reason": detail["reason"],
            "evidence": detail.get("evidence", []),
        }
        pattern = (detail.get("meta") or {}).get("experience_pattern")
        if pattern:
            scores[key]["experience_pattern"] = pattern
    return {
        "jd": jd_id,
        "resume": resume_id,
        "config": config_id,
        "parsed_jd": {
            k: parsed_jd.get(k)
            for k in (
                "job_title",
                "degree_requirement",
                "major_preference",
                "required_skills",
                "bonus_skills",
                "internship_requirement",
                "competency_requirements",
            )
        },
        "parsed_resume": {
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
        },
        "scores": scores,
        "risk": {
            "level": risk["risk_level"],
            "points": risk["risk_points"],
            "summary": risk["risk_summary"],
        },
        "decision": {
            "result": decision["screening_result"],
            "reasons": decision["screening_reasons"],
        },
        "interview": {
            "questions": plan["interview_questions"],
            "focus_points": plan["focus_points"],
            "summary": plan["interview_summary"],
        },
    }


results = []
for jd_id in cases["jds"]:
    for resume_id in cases["resumes"]:
        results.append(run(jd_id, resume_id, None))
for jd_id, resume_id, config_id in cases["config_cases"]:
    results.append(run(jd_id, resume_id, config_id))

out_path.write_text(json.dumps(results, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
summary: dict[str, int] = {}
for item in results:
    summary[item["decision"]["result"]] = summary.get(item["decision"]["result"], 0) + 1
print(len(results), "cases", summary)
