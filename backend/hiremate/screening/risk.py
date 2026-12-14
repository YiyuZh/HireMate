"""Rule-based candidate risk analysis (high / medium / low)."""

from __future__ import annotations

from typing import Any

from .scorer import score_values as extract_score_values
from .text import norm_text

_DATA_SIGNALS = ("sql", "python", "数据分析", "指标", "报表", "可视化", "ab测试", "a/b测试")
_RESEARCH_SIGNALS = ("用户访谈", "问卷", "可用性", "研究报告", "定性研究", "定量研究", "洞察")
_USER_RESEARCH_EXTRA_SIGNALS = (*_RESEARCH_SIGNALS, "研究项目")
_DATA_METRIC_SIGNALS = ("指标", "漏斗", "转化", "留存", "同比", "环比", "口径")
_DATA_RESULT_SIGNALS = ("提升", "下降", "%", "结论", "洞察", "建议")
_RESEARCH_METHOD_SIGNALS = ("访谈", "问卷", "可用性", "样本", "研究方法", "定性", "定量")
_RESEARCH_OUTPUT_SIGNALS = ("洞察", "结论", "研究报告", "建议", "发现")


def _to_scores(scores_input: dict[str, Any] | None) -> dict[str, int]:
    if not scores_input:
        return {}
    sample = next(iter(scores_input.values()))
    if isinstance(sample, dict) and "score" in sample:
        return extract_score_values(scores_input)
    return {key: int(value) for key, value in scores_input.items()}


def _timeline_unclear(fragments: list[dict[str, Any]]) -> bool:
    if not fragments:
        return True
    return sum(1 for fragment in fragments if fragment.get("time_found")) == 0


def _support_for_skills(fragments: list[dict[str, Any]]) -> bool:
    return any(fragment.get("action_keywords") or fragment.get("result_keywords") for fragment in fragments)


def _vague_experience_ratio(fragments: list[dict[str, Any]]) -> float:
    if not fragments:
        return 1.0
    vague = sum(
        1
        for fragment in fragments
        if not fragment.get("action_keywords") and not fragment.get("result_keywords")
    )
    return vague / len(fragments)


def _resume_context_blob(resume_data: dict[str, Any], fragments: list[dict[str, Any]]) -> str:
    skills = norm_text(" ".join(resume_data.get("skills") or []))
    raw_blob = norm_text(" ".join((fragment.get("raw_text") or "") for fragment in fragments))
    return f"{skills} {raw_blob}"


def _is_data_analyst_context(context_blob: str) -> bool:
    data_hit = sum(1 for signal in _DATA_SIGNALS if signal in context_blob)
    research_hit = sum(1 for signal in _RESEARCH_SIGNALS if signal in context_blob)
    return data_hit >= 2 and data_hit >= research_hit


def _is_user_research_context(context_blob: str) -> bool:
    return ("用户研究" in context_blob) or (sum(1 for signal in _USER_RESEARCH_EXTRA_SIGNALS if signal in context_blob) >= 2)


def analyze_risk(
    parsed_resume: dict[str, Any],
    scores_input: dict[str, Any] | None = None,
    resume_text: str | None = None,
) -> dict[str, Any]:
    """Identify high / medium / low screening risks from parsed resume and scores."""
    scores = _to_scores(scores_input)
    exp_score = scores.get("experience")
    skill_score = scores.get("skills")
    expression_score = scores.get("expression")

    has_struct = bool(parsed_resume)
    fragments = (parsed_resume.get("internships") or []) + (parsed_resume.get("projects") or [])
    skills = parsed_resume.get("skills") or []

    points: list[str] = []
    high_flags = 0
    medium_flags = 0

    key_missing = not parsed_resume.get("education") or not parsed_resume.get("degree") or not fragments
    if has_struct and key_missing:
        points.append("关键信息存在缺失（教育/经历字段不完整），建议人工补充核验。")
        high_flags += 1

    if has_struct and _timeline_unclear(fragments):
        points.append("经历时间线不清晰，难以判断持续时长与投入深度。")
        medium_flags += 1

    has_skill_support = _support_for_skills(fragments)
    if skills and not has_skill_support:
        points.append("技能有罗列但缺少项目/实习中的应用证据，建议面试重点追问。")
        medium_flags += 1

    vague_ratio = _vague_experience_ratio(fragments) if has_struct else 0.0
    if has_struct and vague_ratio >= 0.6:
        points.append("经历描述偏空泛，缺少动作与结果细节，证据强度有限。")
        medium_flags += 1

    context_blob = _resume_context_blob(parsed_resume, fragments)
    fragments_text = norm_text(" ".join((fragment.get("raw_text") or "") for fragment in fragments))

    if _is_data_analyst_context(context_blob):
        has_metric_signal = any(keyword in fragments_text for keyword in _DATA_METRIC_SIGNALS)
        has_result_signal = any(keyword in fragments_text for keyword in _DATA_RESULT_SIGNALS)
        if skills and not has_skill_support:
            points.append("技能缺少项目支撑：技能有罗列，但缺少可验证的数据项目/实习证据。")
            medium_flags += 1
        if not has_metric_signal:
            points.append("指标分析经验不足：缺少指标体系、口径或关键指标分析证据。")
            medium_flags += 1
        if not has_result_signal or vague_ratio >= 0.6:
            points.append("数据结论表达空泛：有分析过程但业务结论与可落地建议不足。")
            medium_flags += 1

    if _is_user_research_context(context_blob):
        has_method_signal = any(keyword in fragments_text for keyword in _RESEARCH_METHOD_SIGNALS)
        has_output_signal = any(keyword in fragments_text for keyword in _RESEARCH_OUTPUT_SIGNALS)
        if not has_method_signal:
            points.append("方法论证据不足：缺少访谈/问卷/可用性测试等研究方法证据。")
            medium_flags += 1
        if vague_ratio >= 0.6:
            points.append("研究经历过于空泛：描述偏执行层，缺少研究过程与关键发现。")
            medium_flags += 1
        if not has_output_signal:
            points.append("缺少可验证研究产出：未体现洞察结论、研究报告或可落地建议。")
            medium_flags += 1

    if exp_score is not None and exp_score <= 2:
        points.append("相关经历匹配度较低，与 AI 产品经理实习岗位关联偏弱。")
        high_flags += 1
    elif exp_score == 3:
        points.append("相关经历匹配度一般，建议在面试中核验岗位相关职责。")
        medium_flags += 1

    if skill_score is not None and skill_score <= 2:
        points.append("技能匹配度偏低，关键能力与岗位要求存在差距。")
        high_flags += 1

    if expression_score is not None and expression_score == 1:
        points.append("表达完整度较低，当前信息不足以稳定判断。")
        high_flags += 1

    if resume_text is not None and len((resume_text or "").strip()) < 120:
        points.append("简历文本长度较短，可能遗漏关键事实。")
        medium_flags += 1

    if high_flags >= 1:
        level = "high"
        summary = "存在高风险项：当前证据不足以直接推荐进入下一轮，建议优先人工复核或暂不推荐。"
    elif medium_flags >= 1:
        level = "medium"
        summary = "存在中风险项：建议人工复核，并在面试中围绕风险点做补充验证。"
    else:
        level = "low"
        summary = "整体风险较低：当前信息较完整，可按常规流程进入下一步核验。"
        points = ["未识别到明显高/中风险项，建议按常规面试流程核验关键事实。"]

    return {
        "level": level,
        "points": points[:4],
        "summary": summary,
    }
