"""Screening decision and risk-level adjustment rules."""

from __future__ import annotations

import re
from typing import Any

from .profiles import DEFAULT_THRESHOLDS, ScoringConfig
from .scorer import score_values as extract_score_values

RESULT_PASS = "推荐进入下一轮"
RESULT_REVIEW = "建议人工复核"
RESULT_REJECT = "暂不推荐"


def _to_scores(scores_input: dict[str, Any]) -> dict[str, int]:
    if not scores_input:
        return {}
    sample = next(iter(scores_input.values()))
    if isinstance(sample, dict) and "score" in sample:
        return extract_score_values(scores_input)
    return {key: int(value) for key, value in scores_input.items()}


def _infer_risk_level(risks: list[str]) -> str:
    if not risks:
        return ""
    joined = " ".join(risks)
    if any(token in joined for token in ("真实性", "关键事实缺失", "严重缺失")):
        return "high"
    if any(token in joined for token in ("建议核验", "信息较少", "证据不足")):
        return "medium"
    return "low"


def _detail(scores_input: dict[str, Any], dimension: str) -> dict[str, Any]:
    value = scores_input.get(dimension) if isinstance(scores_input, dict) else None
    return value if isinstance(value, dict) else {}


def _reason_key(text: str) -> str:
    return re.sub(r"[\W_]+", "", str(text or "").strip().lower())


def _append_reason(reasons: list[str], text: str, limit: int = 4) -> None:
    clean = str(text or "").strip().rstrip("。；;，, ")
    if not clean or len(reasons) >= limit:
        return
    key = _reason_key(clean)
    if not key:
        return
    for existing in reasons:
        existing_key = _reason_key(existing)
        if existing_key and (key == existing_key or key in existing_key or existing_key in key):
            return
    reasons.append(clean + "。")


def _skill_hit_summary(skill_detail: dict[str, Any]) -> str:
    for item in skill_detail.get("evidence") or []:
        match = re.search(r"JD 必备技能命中[:：]\s*(\d+)\s*/\s*(\d+)", str(item))
        if match:
            return f"必备技能命中 {match.group(1)}/{match.group(2)}"
    return ""


def _pick_risk_point(risk_points: list[str], existing: list[str], blocked_keywords: list[str]) -> str:
    blocked = [kw.strip() for kw in blocked_keywords if kw and kw.strip()]
    existing_blob = " ".join(existing)
    existing_norm = _reason_key(existing_blob)
    for point in risk_points:
        clean = str(point or "").strip()
        if not clean:
            continue
        if any(kw in clean and kw in existing_blob for kw in blocked):
            continue
        if _reason_key(clean) in existing_norm:
            continue
        return clean
    return ""


def build_decision(
    scores_input: dict[str, Any],
    *,
    risk_level: str | None = None,
    risk_points: list[str] | None = None,
    config: ScoringConfig | None = None,
) -> dict[str, Any]:
    """Produce final screening conclusion (pass / review / reject) and 2-4 reasons."""
    scores = _to_scores(scores_input)
    overall = scores.get("overall", 1)
    exp = scores.get("experience", 1)
    skills = scores.get("skills", 1)
    expression = scores.get("expression", 1)

    thresholds = dict(config.thresholds) if config is not None else dict(DEFAULT_THRESHOLDS)
    pass_line = int(thresholds.get("pass_line", DEFAULT_THRESHOLDS["pass_line"]))
    review_line = int(thresholds.get("review_line", DEFAULT_THRESHOLDS["review_line"]))
    min_exp = int(thresholds.get("min_experience", DEFAULT_THRESHOLDS["min_experience"]))
    min_skill = int(thresholds.get("min_skill", DEFAULT_THRESHOLDS["min_skill"]))
    min_expression = int(thresholds.get("min_expression", DEFAULT_THRESHOLDS["min_expression"]))

    gating = {
        "overall_score": overall,
        "experience_score": exp,
        "skills_score": skills,
        "expression_score": expression,
        "pass_line": pass_line,
        "review_line": review_line,
        "min_experience": min_exp,
        "min_skill": min_skill,
        "min_expression": min_expression,
        "hard_gate_experience": exp >= min_exp,
        "hard_gate_skills": skills >= min_skill,
        "hard_gate_expression": expression >= min_expression,
    }

    if overall >= pass_line and exp >= min_exp and skills >= min_skill and expression >= min_expression:
        base_result = RESULT_PASS
    elif overall < review_line or exp < min_exp or skills < min_skill or expression < min_expression:
        base_result = RESULT_REJECT
    else:
        base_result = RESULT_REVIEW

    cleaned_risks = [str(item or "").strip() for item in (risk_points or []) if str(item or "").strip()]
    normalized_risk = (risk_level or "").strip().lower() or _infer_risk_level(cleaned_risks)

    final_result = base_result
    if normalized_risk == "high":
        final_result = RESULT_REVIEW if base_result == RESULT_PASS else RESULT_REJECT
    elif normalized_risk == "medium":
        if base_result == RESULT_PASS:
            final_result = RESULT_REVIEW
    elif normalized_risk == "low":
        final_result = base_result

    exp_detail = _detail(scores_input, "experience")
    skill_detail = _detail(scores_input, "skills")
    expression_detail = _detail(scores_input, "expression")
    exp_pattern = str((exp_detail.get("meta") or {}).get("experience_pattern") or "").strip()
    exp_reason = str(exp_detail.get("reason") or "").strip()
    skill_reason = str(skill_detail.get("reason") or "").strip()
    expression_reason = str(expression_detail.get("reason") or "").strip()
    skill_hits = _skill_hit_summary(skill_detail)

    reasons: list[str] = []
    blocked_keywords: list[str] = []
    risk_changed = final_result != base_result

    if normalized_risk == "high" and risk_changed:
        _append_reason(
            reasons,
            f"存在高风险或关键事实待核验，风险修正后已从“{base_result}”调整为“{final_result}”，当前不建议直接推进。",
        )
    elif normalized_risk == "medium" and risk_changed:
        _append_reason(
            reasons,
            f"存在待核验风险点，风险修正后已从“{base_result}”调整为“{final_result}”，建议先补充核验再决定是否推进。",
        )

    if final_result == RESULT_REJECT:
        if exp <= 2 and skills <= 2:
            _append_reason(reasons, "岗位核心能力证据整体偏弱，相关经历与关键技能都未达到直接推进要求")
        if exp <= 2:
            if exp_pattern == "generic_execution_only":
                _append_reason(reasons, "与岗位直接相关的项目/实习证据不足，经历描述主要停留在通用执行层")
            elif exp_pattern == "method_without_outcome":
                _append_reason(reasons, "有一定岗位相关方法信号，但缺少明确产出或结果，相关经历暂不足以支撑推进")
            else:
                _append_reason(reasons, exp_reason or "与岗位直接相关的项目/实习证据不足，相关经历匹配度偏低")
            blocked_keywords.extend(["相关经历", "项目", "实习"])
        elif exp == 3:
            _append_reason(reasons, exp_reason or "相关经历有一定匹配，但岗位直接相关的方法、产出或结果证据还不够完整")
            blocked_keywords.extend(["相关经历", "岗位相关"])

        if skills <= 2:
            msg = f"JD 关键技能命中不足（{skill_hits}），当前技能证据难以支撑岗位要求" if skill_hits else "JD 关键技能命中不足，当前技能证据难以支撑岗位要求"
            _append_reason(reasons, msg)
            blocked_keywords.extend(["技能", "SQL", "指标", "方法技能"])
        elif skills == 3 and len(reasons) < 3:
            _append_reason(reasons, skill_reason or "JD 关键技能有部分命中，但项目/实习中的应用证据还不够稳定")
            blocked_keywords.extend(["技能", "方法技能"])

        if expression == 1:
            _append_reason(reasons, "简历关键信息缺失，难以稳定判断经历真实性与岗位匹配")
            blocked_keywords.extend(["关键信息", "表达完整度", "信息不足"])
        elif expression == 2 and len(reasons) < 3:
            _append_reason(
                reasons,
                expression_reason or "简历时间线、职责或结果信息不够完整，当前判断仍需补充材料或面试核验",
            )
            blocked_keywords.extend(["时间线", "表达完整度", "信息不足"])

        if not reasons:
            _append_reason(
                reasons,
                f"整体岗位匹配度尚未达到当前岗位的推进标准（综合推荐度 {overall}/5，岗位复核线 {review_line}/5）",
            )

    elif final_result == RESULT_REVIEW:
        if exp <= 2:
            if exp_pattern == "generic_execution_only":
                _append_reason(reasons, "与岗位直接相关的项目/实习证据不足，建议围绕真实职责与代表项目继续核验")
            elif exp_pattern == "method_without_outcome":
                _append_reason(reasons, "有一定岗位相关方法信号，但缺少明确产出或结果，建议面试追问实际贡献")
            else:
                _append_reason(reasons, exp_reason or "相关经历支撑偏弱，建议围绕岗位直接相关职责继续核验")
            blocked_keywords.extend(["相关经历", "项目", "实习"])
        elif exp == 3:
            _append_reason(reasons, exp_reason or "相关经历有一定匹配，但岗位直接相关的职责与成果证据仍需核验")
            blocked_keywords.extend(["相关经历", "岗位相关"])

        if skills <= 2:
            msg = (
                f"JD 关键技能命中不足（{skill_hits}），建议重点核验关键工具和方法是否真实可用"
                if skill_hits
                else "JD 关键技能命中不足，建议重点核验关键工具和方法是否真实可用"
            )
            _append_reason(reasons, msg)
            blocked_keywords.extend(["技能", "SQL", "指标", "方法技能"])
        elif skills == 3 and len(reasons) < 3:
            _append_reason(reasons, skill_reason or "JD 关键技能有部分命中，建议结合项目细节确认实际熟练度")
            blocked_keywords.extend(["技能", "方法技能"])

        if expression == 1:
            _append_reason(reasons, "简历关键信息缺失，建议先补充时间线、职责和结果信息再做判断")
            blocked_keywords.extend(["关键信息", "表达完整度", "信息不足"])
        elif expression == 2 and len(reasons) < 3:
            _append_reason(reasons, expression_reason or "简历信息不够完整，建议围绕时间线和实际产出补充核验")
            blocked_keywords.extend(["时间线", "表达完整度", "信息不足"])

        if not reasons:
            _append_reason(reasons, "整体匹配度处于可讨论区间，建议围绕岗位关键能力补充追问后再决定是否推进")

    else:
        _append_reason(reasons, f"综合推荐度达到岗位推进线（{overall}/5），且关键门槛均已达标")
        _append_reason(reasons, "相关经历、技能和表达完整度均能支撑进入下一轮进一步核验")

    if normalized_risk == "high" and not risk_changed:
        _append_reason(reasons, "存在高风险或关键事实待核验，当前不建议直接推进")
    elif normalized_risk == "medium" and not risk_changed:
        _append_reason(reasons, "存在待核验风险点，建议围绕关键事实补充核验后再决定是否推进")

    picked = _pick_risk_point(cleaned_risks, reasons, blocked_keywords)
    if picked and (normalized_risk in {"high", "medium"} or final_result != RESULT_PASS):
        prefix = "高风险关注点" if normalized_risk == "high" else "待核验点"
        _append_reason(reasons, f"{prefix}：{picked}")

    rule_summary = (
        f"规则摘要：综合推荐度 {overall}/5；相关经历 {exp}/{min_exp}；"
        f"技能 {skills}/{min_skill}；表达完整度 {expression}/{min_expression}"
    )
    if len(reasons) < 2:
        if final_result == RESULT_PASS:
            _append_reason(reasons, f"当前未识别到会阻断推进的风险修正（风险等级：{normalized_risk or '未显式给出'}）")
        else:
            _append_reason(reasons, rule_summary)
    elif len(reasons) < 4 and final_result != RESULT_PASS:
        _append_reason(reasons, rule_summary)

    return {
        "result": final_result,
        "base_result": base_result,
        "reasons": reasons[:4],
        "gating": gating,
    }
