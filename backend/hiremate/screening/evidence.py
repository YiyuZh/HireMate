"""Grounded evidence snippet extraction for screening explainability and AI review."""

from __future__ import annotations

import re
from typing import Any

from .profiles import RoleProfile
from .text import dedupe

_METHOD_SIGNALS = (
    "需求分析", "PRD", "原型", "原型设计", "SQL", "Python", "用户访谈", "问卷", "问卷设计",
    "可用性测试", "可用性", "指标", "A/B", "A/B测试", "AB测试", "大模型", "Prompt", "RAG", "Agent",
)
_RESULT_SIGNALS = ("提升", "降低", "增长", "优化", "转化", "效率", "结论", "留存", "复盘", "洞察", "上线", "%")
_RISK_SIGNALS = ("协助", "参与", "了解", "熟悉", "接触", "辅助")
_TIME_RE = re.compile(r"(19|20)\d{2}(?:[./-]\d{1,2}|年\d{1,2}月)?")
_SENTENCE_SPLIT = re.compile(r"[\n。；;！？!?]+")


def _norm(text: str) -> str:
    return re.sub(r"[\s\u3000\-_/／|｜]+", "", (text or "").lower())


def _hits(text: str, keywords: list[str]) -> list[str]:
    text_norm = _norm(text)
    matched: list[str] = []
    seen: set[str] = set()
    for kw in keywords:
        clean = str(kw or "").strip()
        key = _norm(clean)
        if not key or key in seen:
            continue
        if key in text_norm:
            seen.add(key)
            matched.append(clean)
    return matched


def _clean_text(text: str) -> str:
    cleaned = re.sub(r"\s+", " ", (text or "").replace("\r\n", "\n").replace("\r", "\n")).strip()
    cleaned = re.sub(r"^[\-•·●▪◦\d.、()（）\[\]]+\s*", "", cleaned).strip()
    return cleaned.strip("，,；;。.!?！？")


def _trim(text: str, max_len: int = 110) -> str:
    clean = _clean_text(text)
    if len(clean) <= max_len:
        return clean
    return clean[: max_len - 1].rstrip("，,；; ") + "…"


def collect_evidence(
    parsed_resume: dict[str, Any],
    parsed_jd: dict[str, Any],
    profile: RoleProfile,
    *,
    limit: int = 6,
) -> list[dict[str, Any]]:
    """Extract top grounded resume evidence items with stable evidence_id values."""
    jd_keywords = dedupe([*(parsed_jd.get("required_skills") or []), *(parsed_jd.get("bonus_skills") or [])])
    method_keywords = dedupe(
        [
            *_METHOD_SIGNALS,
            *profile.experience_method_keywords,
            *profile.experience_ai_keywords,
            *profile.experience_eval_keywords,
        ]
    )
    result_keywords = list(_RESULT_SIGNALS)
    risk_keywords = list(_RISK_SIGNALS)

    candidates: list[dict[str, Any]] = []
    sources = [
        ("实习", parsed_resume.get("internships") or []),
        ("项目", parsed_resume.get("projects") or []),
    ]
    for source_name, fragments in sources:
        for fragment in fragments:
            raw = _clean_text(str((fragment or {}).get("raw_text") or ""))
            if len(raw) < 10:
                continue
            units = [raw, *[_clean_text(part) for part in _SENTENCE_SPLIT.split(raw) if len(_clean_text(part)) >= 12]]
            best: dict[str, Any] | None = None
            for unit in dedupe(units):
                jd_hits = _hits(unit, jd_keywords)
                method_hits = _hits(unit, method_keywords)
                result_hits = _hits(unit, result_keywords)
                risk_hits = _hits(unit, risk_keywords)

                score = 20
                if jd_hits and (method_hits or result_hits):
                    score += 120
                    tag = "JD命中+方法/结果"
                elif method_hits and result_hits:
                    score += 95
                    tag = "方法+结果证据"
                elif result_hits:
                    score += 80
                    tag = "结果证据"
                elif method_hits:
                    score += 75
                    tag = "方法证据"
                elif jd_hits:
                    score += 65
                    tag = "JD命中"
                elif risk_hits:
                    score += 40
                    tag = "待核验描述"
                else:
                    tag = "经历片段"

                score += len(jd_hits) * 12 + len(method_hits) * 8 + len(result_hits) * 9
                if _TIME_RE.search(unit):
                    score += 5
                item = {
                    "source": source_name,
                    "text": _trim(unit),
                    "tag": tag,
                    "matched_keywords": dedupe([*jd_hits, *method_hits, *result_hits])[:5],
                    "_score": score,
                }
                if best is None or (item["_score"], len(item["text"])) > (best["_score"], len(best["text"])):
                    best = item
            if best is not None:
                candidates.append(best)

    edu_parts = [str(parsed_resume.get(field) or "").strip() for field in ("degree", "major", "graduation_date")]
    edu_line = str(parsed_resume.get("education") or "").strip() or " / ".join(part for part in edu_parts if part)
    if edu_line:
        candidates.append(
            {
                "source": "教育",
                "text": _trim(edu_line, max_len=90),
                "tag": "教育背景",
                "matched_keywords": [part for part in edu_parts if part][:3],
                "_score": 55,
            }
        )

    skills = parsed_resume.get("skills") or []
    if skills:
        candidates.append(
            {
                "source": "技能",
                "text": "、".join(skills[:10]),
                "tag": "技能清单",
                "matched_keywords": skills[:5],
                "_score": 48,
            }
        )

    ranked = sorted(candidates, key=lambda item: (item["_score"], len(item["text"])), reverse=True)
    results: list[dict[str, Any]] = []
    seen_norms: list[str] = []
    for item in ranked:
        normed = _norm(item["text"])
        if not normed or any(normed == prev or normed in prev or prev in normed for prev in seen_norms):
            continue
        seen_norms.append(normed)
        results.append(
            {
                "evidence_id": f"ev_{len(results) + 1}",
                "source": item["source"],
                "text": item["text"],
                "tag": item["tag"],
                "matched_keywords": item["matched_keywords"],
            }
        )
        if len(results) >= limit:
            break
    return results
