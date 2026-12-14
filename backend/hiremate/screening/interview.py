"""Rule-based interview follow-up plan (questions, focus points, summary)."""

from __future__ import annotations

from typing import Any

from .decision import RESULT_PASS, RESULT_REVIEW
from .scorer import score_values as extract_score_values
from .text import dedupe


def _to_scores(scores_input: dict[str, Any]) -> dict[str, int]:
    if not scores_input:
        return {}
    sample = next(iter(scores_input.values()))
    if isinstance(sample, dict) and "score" in sample:
        return extract_score_values(scores_input)
    return {key: int(value) for key, value in scores_input.items()}


def _evidence_snippets(parsed_resume: dict[str, Any], limit: int = 2) -> list[str]:
    fragments = (parsed_resume.get("internships") or []) + (parsed_resume.get("projects") or [])
    snippets: list[str] = []
    for fragment in fragments:
        raw = (fragment.get("raw_text") or "").strip()
        if raw:
            snippets.append(raw if len(raw) <= 55 else raw[:54] + "…")
        if len(snippets) >= limit:
            break
    return snippets


def build_interview_plan(
    *,
    parsed_jd: dict[str, Any],
    parsed_resume: dict[str, Any],
    scores_input: dict[str, Any],
    risk_result: dict[str, Any],
    screening_result: str,
) -> dict[str, Any]:
    """Generate 3-5 structured follow-up questions, 2-4 focus points and a summary."""
    scores = _to_scores(scores_input)
    exp_score = scores.get("experience", 1)
    skill_score = scores.get("skills", 1)
    edu_score = scores.get("education", 1)

    required_skills = parsed_jd.get("required_skills") or []
    risk_points = risk_result.get("points") or []
    risk_level = risk_result.get("level") or ""
    snippets = _evidence_snippets(parsed_resume)

    questions = [
        "请你选一段最相关的实习/项目经历，按“背景-目标-你的职责-结果”完整说明，并明确你个人负责的部分。",
        "如果要把该经历中的方案再优化一次，你会如何定义核心用户问题、优先级和版本范围？",
    ]
    if any(skill in required_skills for skill in ("SQL", "Python", "数据分析", "A/B 测试", "A/B测试")):
        questions.append("请结合你的项目说明一次你如何定义指标、做数据分析，并基于结果推动产品决策。")
    else:
        questions.append("请举例说明你如何用数据验证产品判断，而不是只凭直觉。")

    if any(skill in required_skills for skill in ("LLM", "大模型", "Prompt")):
        questions.append("你在 AI/大模型相关任务中做过哪些具体工作？如何评估效果并处理模型输出不稳定的问题？")
    else:
        questions.append("你如何理解 AI 产品经理与传统产品经理在问题定义和验证方式上的差异？")

    if risk_points:
        questions.append(f"针对风险点“{risk_points[0]}”，请补充可验证事实（时间、角色、产出）。")

    questions = dedupe(questions)[:5]
    if len(questions) < 3:
        questions.append("请补充一个你独立推动并落地的案例，重点说明你做出的关键判断。")

    focus_points = [
        "项目真实职责与个人贡献边界",
        "产品思维（问题定义、优先级、方案取舍）",
    ]
    if skill_score <= 3 or any(skill in required_skills for skill in ("SQL", "Python", "数据分析")):
        focus_points.append("数据分析与指标驱动决策能力")
    if any(skill in required_skills for skill in ("LLM", "大模型", "Prompt")):
        focus_points.append("AI/大模型应用理解与评估思路")
    if risk_level in {"high", "medium"}:
        focus_points.append("风险点事实核验（时间线、证据、结果真实性）")
    focus_points = dedupe(focus_points)[:4]

    if screening_result == RESULT_PASS:
        prefix = "候选人整体匹配度较好，建议以能力深挖为主。"
    elif screening_result == RESULT_REVIEW:
        prefix = "候选人存在待核验点，建议结构化追问后再决策。"
    else:
        prefix = "候选人当前证据偏弱，建议聚焦关键短板核验。"

    summary_parts = [
        prefix,
        f"当前分数：经历 {exp_score}/5，技能 {skill_score}/5，教育 {edu_score}/5。",
    ]
    if snippets:
        summary_parts.append(f"可优先围绕这些经历提问：{'; '.join(snippets)}。")
    if risk_points:
        summary_parts.append(f"重点风险：{risk_points[0]}。")

    return {
        "questions": questions,
        "focus_points": focus_points,
        "summary": " ".join(summary_parts),
    }
