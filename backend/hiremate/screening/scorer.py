"""Five-dimension rule scoring (1-5 each), with a reason and evidence per dimension.

The four base dimensions are scored independently; "overall" is their
weighted average, capped by hard rules (weak experience or skills, several
low dimensions, template hard gates). The rules are ported unchanged from
the original HireMate scorer; ``tests/test_legacy_parity.py`` checks that.
"""

from __future__ import annotations

from typing import Any

from .profiles import (
    AI_PM,
    BASE_DIMENSIONS,
    DATA_ANALYST,
    GENERAL_PM,
    HARD_GATES,
    SHORT_LABELS,
    USER_RESEARCH,
    RoleProfile,
    ScoringConfig,
)
from .text import clip_score, collect_keyword_hits, extend_unique, norm_text, snippet, yes_no

_SKILL_ALIAS_GROUPS = [
    {"llm", "大模型", "大语言模型"},
    {"prompt", "提示词", "promptengineering", "提示词工程"},
    {"rag", "检索增强生成", "检索增强"},
    {"agent", "智能体", "aiagent"},
    {"知识库", "knowledgebase", "kb"},
    {"模型评估", "评估", "evaluation", "eval"},
    {"数据分析", "分析", "datainsight", "dataanalysis"},
    {"prd", "需求文档", "产品需求文档"},
    {"原型", "原型设计", "axure", "figma"},
    {"用户研究", "访谈", "问卷", "可用性测试"},
    {"ab测试", "a/b测试", "a/b 测试"},
]

_GENERIC_ACTION_KEYWORDS = ["负责", "参与", "协助", "配合", "推动", "协调", "跟进", "支持", "落地", "分析"]
_BASE_OUTPUT_KEYWORDS = ["文档", "报告", "方案", "原型", "策略", "结论", "洞察", "看板", "报表"]
_EXTRA_RESULT_KEYWORDS = ["提升", "增长", "降低", "转化", "留存", "效率", "准确率", "召回率", "结论", "洞察", "复盘"]
_PM_SUPPORT_KEYWORDS = ["需求分析", "需求拆解", "prd", "需求文档", "原型", "竞品", "竞品分析", "产品方案", "上线", "复盘"]
_PM_SECONDARY_KEYWORDS = ["用户研究", "用户访谈", "ab测试", "a/b测试"]
_DATA_SUPPORT_KEYWORDS = [
    "sql", "python", "数据分析", "业务分析", "指标", "指标体系", "报表", "看板", "可视化", "实验", "ab测试", "a/b测试", "分析报告",
]
_SQL_OR_METRIC_KEYWORDS = ["sql", "指标", "指标体系", "报表", "看板", "可视化", "实验", "ab测试", "a/b测试", "python"]
_RESEARCH_METHOD_KEYWORDS = ["用户访谈", "访谈", "访谈提纲", "问卷", "问卷设计", "可用性测试", "定性研究", "定量研究", "用户研究", "研究方案"]
_RESEARCH_SUPPORT_KEYWORDS = _RESEARCH_METHOD_KEYWORDS + ["样本", "研究报告", "洞察", "研究结论", "建议"]
_MARKET_ACTIVITY_KEYWORDS = ["活动", "运营", "拉新", "投放", "传播", "社媒", "增长运营"]
_PRD_OR_PROTOTYPE_KEYWORDS = ["prd", "需求文档", "原型", "axure", "figma"]
_RELATED_MAJOR_KEYWORDS = ["计算机", "软件", "人工智能", "数据", "统计", "信息", "算法"]

_ROLE_FOCUS_LABELS = {
    "ai_pm": "AI 产品方法与模型/业务落地",
    "general_pm": "产品需求分析与方案落地",
    "data_analyst": "数据分析方法与业务洞察",
    "user_research": "研究方法与洞察输出",
}


def skill_match(required: str, candidate: str) -> bool:
    """Loose skill match: equal, substring, or both in one synonym group."""
    a = norm_text(required)
    b = norm_text(candidate)
    if not a or not b:
        return False
    if a == b or a in b or b in a:
        return True
    return any(a in group and b in group for group in _SKILL_ALIAS_GROUPS)


def _score_education(parsed_jd: dict[str, Any], parsed_resume: dict[str, Any]) -> dict[str, Any]:
    degree_req = parsed_jd.get("degree_requirement", "")
    major_pref = parsed_jd.get("major_preference", "")
    degree = parsed_resume.get("degree", "")
    major = parsed_resume.get("major", "")
    education = parsed_resume.get("education", "")

    high_related = bool(major) and any(k in major for k in _RELATED_MAJOR_KEYWORDS)
    degree_match = False
    if degree_req:
        if "本科" in degree_req and degree in {"本科", "硕士", "研究生", "博士"}:
            degree_match = True
        if "硕士" in degree_req and degree in {"硕士", "研究生", "博士"}:
            degree_match = True

    if degree_match and high_related:
        score, reason = 5, "学历满足要求且专业与 AI PM 岗位高度相关。"
    elif degree_match and major:
        score, reason = 4, "学历满足要求，但专业与岗位相关度一般。"
    elif degree_match:
        score, reason = 3, "学历基本满足要求，但专业信息不足。"
    elif degree and high_related:
        score, reason = 3, "专业相关但学历匹配不明确，建议人工核验。"
    elif degree:
        score, reason = 2, "仅能确认学历信息，匹配证据有限。"
    else:
        score, reason = 1, "教育信息缺失，难以判断教育背景匹配度。"

    evidence = [
        f"JD 学历要求：{degree_req or '未明确'}",
        f"简历学历/专业：{degree or '未提及'} / {major or '未提及'}",
    ]
    if education:
        evidence.append(f"原文片段：{snippet(education)}")
    if major_pref:
        evidence.append(f"JD 专业偏好：{major_pref}")
    return {"score": clip_score(score), "reason": reason, "evidence": evidence, "meta": {}}


def _score_experience(parsed_resume: dict[str, Any], profile: RoleProfile) -> dict[str, Any]:
    fragments = (parsed_resume.get("internships") or []) + (parsed_resume.get("projects") or [])
    if not fragments:
        return {
            "score": 1,
            "reason": "缺少可识别的实习/项目经历证据。",
            "evidence": ["未提取到实习经历或项目经历片段。"],
            "meta": {"experience_pattern": "no_experience", "highlights": []},
        }

    time_hits = sum(1 for f in fragments if f.get("time_found"))
    action_hits = sum(1 for f in fragments if f.get("action_keywords"))
    result_hits = sum(1 for f in fragments if f.get("result_keywords"))
    role_hits = sum(1 for f in fragments if f.get("role_keywords"))

    method_keywords = list(profile.experience_method_keywords)
    ai_keywords = list(profile.experience_ai_keywords)
    eval_keywords = list(profile.experience_eval_keywords)
    core_keywords = list(profile.experience_core_keywords) or method_keywords
    output_keywords = list(dict.fromkeys([*profile.experience_output_keywords, *_BASE_OUTPUT_KEYWORDS]))
    role_kind = profile.key if profile.key in _ROLE_FOCUS_LABELS else "default"
    role_focus_label = _ROLE_FOCUS_LABELS.get(role_kind, "岗位核心方法与产出")

    counts = dict.fromkeys(
        ["ai", "method", "eval", "output", "result", "generic", "core", "ai_f", "method_f", "eval_f", "method_signal_f",
         "output_f", "result_f", "core_f", "generic_f", "generic_only_f", "strong_f", "triad_f"],
        0,
    )
    method_signal_keywords: list[str] = []
    output_signal_keywords: list[str] = []
    result_signal_keywords: list[str] = []
    candidates: list[dict[str, Any]] = []
    normalized_fragments: list[str] = []

    for fragment in fragments:
        raw = (fragment.get("raw_text") or "").strip()
        raw_norm = norm_text(raw)
        normalized_fragments.append(raw_norm)

        ai_matches = collect_keyword_hits(raw_norm, ai_keywords)
        method_matches = collect_keyword_hits(raw_norm, method_keywords)
        eval_matches = collect_keyword_hits(raw_norm, eval_keywords)
        core_matches = collect_keyword_hits(raw_norm, core_keywords)
        output_matches = collect_keyword_hits(raw_norm, output_keywords)
        extra_result_matches = collect_keyword_hits(raw_norm, _EXTRA_RESULT_KEYWORDS)
        result_matches = list(dict.fromkeys(list(fragment.get("result_keywords") or []) + extra_result_matches))
        generic_matches = collect_keyword_hits(raw_norm, _GENERIC_ACTION_KEYWORDS)

        has_method = bool(ai_matches or method_matches or eval_matches)
        has_output = bool(output_matches)
        has_result = bool(result_matches)
        has_core = bool(core_matches)
        has_generic = bool(generic_matches)
        generic_only = has_generic and not (has_method or has_output or has_result or has_core)
        strong = has_method and (has_output or has_result) and has_core
        triad = has_method and has_output and has_result and has_core

        counts["ai"] += len(ai_matches)
        counts["method"] += len(method_matches)
        counts["eval"] += len(eval_matches)
        counts["output"] += len(output_matches)
        counts["result"] += len(result_matches)
        counts["generic"] += len(generic_matches)
        counts["core"] += len(core_matches)
        counts["ai_f"] += bool(ai_matches)
        counts["method_f"] += bool(method_matches)
        counts["eval_f"] += bool(eval_matches)
        counts["method_signal_f"] += has_method
        counts["output_f"] += has_output
        counts["result_f"] += has_result
        counts["core_f"] += has_core
        counts["generic_f"] += has_generic
        counts["generic_only_f"] += generic_only
        counts["strong_f"] += strong
        counts["triad_f"] += triad

        extend_unique(method_signal_keywords, ai_matches + method_matches + eval_matches + core_matches)
        extend_unique(output_signal_keywords, output_matches)
        extend_unique(result_signal_keywords, result_matches)

        labels: list[str] = []
        if has_core:
            labels.append("模板命中")
        if has_method:
            labels.append("方法")
        if has_output:
            labels.append("产出")
        if has_result:
            labels.append("结果")
        if generic_only or (has_generic and not labels):
            labels.append("通用执行")

        rank = 0
        if triad:
            rank += 7
        elif strong:
            rank += 5
        elif has_method and (has_output or has_result):
            rank += 4
        elif has_method:
            rank += 2
        rank += 2 if has_core else 0
        rank += 1 if has_output else 0
        rank += 1 if has_result else 0
        rank -= 1 if generic_only else 0

        candidates.append(
            {
                "rank": rank,
                "raw": raw,
                "label": "+".join(labels) if labels else "一般经历",
                "tags": labels,
                "keywords": list(dict.fromkeys((ai_matches + method_matches + eval_matches + core_matches + output_matches + result_matches)[:3])),
            }
        )

    has_ai_or_method = (counts["ai_f"] + counts["method_f"] + counts["eval_f"]) > 0
    has_output_signal = counts["output_f"] > 0
    has_result_signal = counts["result_f"] > 0
    has_core_support = counts["core_f"] > 0
    has_method_output_result = counts["triad_f"] > 0
    has_method_and_output_or_result = counts["strong_f"] > 0 or (has_ai_or_method and (has_output_signal or has_result_signal))

    def any_fragment(keywords: list[str]) -> bool:
        return any(any(k in raw_norm for k in keywords) for raw_norm in normalized_fragments)

    has_prd_or_prototype = any_fragment(_PRD_OR_PROTOTYPE_KEYWORDS)
    has_pm_project_support = has_core_support and any_fragment(_PM_SUPPORT_KEYWORDS)
    has_pm_secondary_support = any_fragment(_PM_SECONDARY_KEYWORDS)
    has_data_project_support = has_core_support and any_fragment(_DATA_SUPPORT_KEYWORDS)
    has_research_project_support = has_core_support and any_fragment(_RESEARCH_METHOD_KEYWORDS)
    has_ai_project_support = counts["ai_f"] > 0
    has_sql_or_metric_support = any_fragment(_SQL_OR_METRIC_KEYWORDS)
    has_research_method_support = any_fragment(_RESEARCH_METHOD_KEYWORDS)
    market_activity_only = bool(normalized_fragments) and all(
        any(k in raw_norm for k in _MARKET_ACTIVITY_KEYWORDS) and not any(k in raw_norm for k in _RESEARCH_SUPPORT_KEYWORDS)
        for raw_norm in normalized_fragments
    )

    role_high_support = has_core_support
    role_top_support = has_method_output_result and has_core_support
    if role_kind == "ai_pm":
        role_high_support = has_pm_project_support and has_ai_project_support and (has_prd_or_prototype or has_output_signal)
        role_top_support = role_high_support and has_prd_or_prototype and has_method_output_result
    elif role_kind == "general_pm":
        role_high_support = has_pm_project_support and (has_prd_or_prototype or has_pm_secondary_support)
        role_top_support = role_high_support and has_prd_or_prototype and has_method_output_result
    elif role_kind == "data_analyst":
        role_high_support = has_data_project_support and has_sql_or_metric_support
        role_top_support = role_high_support and has_method_output_result
    elif role_kind == "user_research":
        role_high_support = has_research_project_support and has_research_method_support and not market_activity_only
        role_top_support = role_high_support and has_method_output_result and has_output_signal

    score = 2
    if has_ai_or_method or has_core_support:
        score = 3
    if has_method_and_output_or_result and role_high_support:
        score = 4
    if has_method_output_result and role_top_support:
        score = 5

    if not has_ai_or_method and counts["generic_f"] > 0:
        score = min(score, 2, profile.hard_cap_when_generic_only)
    elif has_ai_or_method and not (has_output_signal or has_result_signal):
        score = min(score, 3)
    if role_kind == "ai_pm" and not has_ai_project_support:
        score = min(score, 3)
    if role_kind in {"ai_pm", "general_pm"} and score >= 4 and not has_prd_or_prototype and not has_output_signal:
        score = min(score, 3)
    if role_kind == "data_analyst" and score >= 4 and not has_sql_or_metric_support:
        score = min(score, 3)
    if role_kind == "user_research" and market_activity_only:
        score = min(score, 2 if not has_research_method_support else 3)
    score = clip_score(score)

    method_preview_values = method_signal_keywords[:3]
    output_preview_values = [v for v in output_signal_keywords if v not in method_preview_values][:3]
    result_preview_values = [
        v for v in result_signal_keywords if v not in method_preview_values and v not in output_preview_values
    ][:3] or result_signal_keywords[:3]
    method_preview = "、".join(method_preview_values)
    output_preview = "、".join(output_preview_values)
    result_preview = "、".join(result_preview_values)

    if not has_ai_or_method and counts["generic_f"] > 0:
        pattern = "generic_execution_only"
        reason = f"经历主要停留在“负责/推动/协调”等通用执行描述，缺少与 {role_focus_label} 直接相关的方法、产出和结果证据。"
    elif has_ai_or_method and not (has_output_signal or has_result_signal):
        pattern = "method_without_outcome"
        reason = f"已出现 {method_preview or '岗位相关方法'} 等方法信号，但缺少明确产出或结果，相关经历暂不宜给到高分。"
    elif score >= 5:
        pattern = "strong_template_match"
        reason = (
            f"同时呈现 {method_preview or '岗位相关方法'} 等方法，具备 {output_preview or '关键交付'} 与 "
            f"{result_preview or '结果信号'}，且与 {role_focus_label} 高度匹配。"
        )
    elif score == 4:
        pattern = "method_output_or_result"
        reason = (
            f"具备 {method_preview or '岗位相关方法'}，并给出了 {output_preview or result_preview or '产出/结果'} 等证据，"
            f"与 {role_focus_label} 的核心任务较为匹配。"
        )
    else:
        pattern = "partial_template_match"
        reason = (
            f"有 {method_preview or '部分岗位相关方法'} 与 {output_preview or result_preview or '零散产出/结果'} 证据，"
            f"但与 {role_focus_label} 的直接匹配仍不够完整，建议面试继续核验。"
        )

    evidence = [
        f"关键链路：方法({counts['method_signal_f']})/产出({counts['output_f']})/结果({counts['result_f']})/仅通用执行({counts['generic_only_f']})",
        f"完整度信号：时间({time_hits})/动作({action_hits})/结果({result_hits})/角色({role_hits})",
    ]
    if role_kind == "ai_pm":
        evidence.append(
            f"AI 产品支撑：{yes_no(has_ai_project_support)}；产品任务支撑：{yes_no(has_pm_project_support)}；PRD/原型：{yes_no(has_prd_or_prototype)}"
        )
    elif role_kind == "general_pm":
        evidence.append(
            f"产品任务支撑：{yes_no(has_pm_project_support)}；PRD/原型：{yes_no(has_prd_or_prototype)}；需求/用户/A-B/上线复盘命中：{yes_no(has_core_support)}"
        )
    elif role_kind == "data_analyst":
        evidence.append(
            f"数据分析支撑：{yes_no(has_data_project_support)}；SQL/指标/报表/实验：{yes_no(has_sql_or_metric_support)}；业务结论/洞察：{yes_no(has_result_signal)}"
        )
    elif role_kind == "user_research":
        evidence.append(
            f"研究任务支撑：{yes_no(has_research_project_support)}；访谈/问卷/可用性：{yes_no(has_research_method_support)}；市场活动替代风险：{'是' if market_activity_only else '否'}"
        )
    else:
        evidence.append(
            f"模板命中：核心任务({counts['core_f']})；方法关键词({counts['method'] + counts['eval'] + counts['ai']})；产出关键词({counts['output']})；结果关键词({counts['result']})"
        )

    ranked = sorted(candidates, key=lambda c: (c["rank"], len(c["keywords"]), len(c["raw"])), reverse=True)
    for candidate in ranked[:2]:
        hint = f"；命中：{'、'.join(candidate['keywords'])}" if candidate["keywords"] else ""
        evidence.append(f"代表片段（{candidate['label']}）：{snippet(candidate['raw'], max_len=60)}{hint}")

    highlights = [
        {"text": c["raw"], "tags": c["tags"], "keywords": c["keywords"]} for c in ranked[:4] if c["rank"] > 0
    ]
    return {
        "score": score,
        "reason": reason,
        "evidence": evidence,
        "meta": {
            "experience_pattern": pattern,
            "has_ai_or_method": has_ai_or_method,
            "has_data_project_support": has_data_project_support,
            "has_research_project_support": has_research_project_support,
            "has_pm_project_support": has_pm_project_support,
            "has_prd_or_prototype": has_prd_or_prototype,
            "market_activity_only": market_activity_only,
            "has_output_signal": has_output_signal,
            "has_result_signal": has_result_signal,
            "has_method_output_result": has_method_output_result,
            "highlights": highlights,
        },
    }


def _score_skills(parsed_jd: dict[str, Any], parsed_resume: dict[str, Any], profile: RoleProfile) -> dict[str, Any]:
    required = parsed_jd.get("required_skills") or []
    bonus = parsed_jd.get("bonus_skills") or []
    resume_skills = parsed_resume.get("skills") or []

    required_hits = [skill for skill in required if any(skill_match(skill, rs) for rs in resume_skills)]
    bonus_hits = [skill for skill in bonus if any(skill_match(skill, rs) for rs in resume_skills)]
    focus_hits = [focus for focus in profile.skill_focus_keywords if any(skill_match(focus, rs) for rs in resume_skills)]

    if required:
        hit_rate = len(required_hits) / len(required)
        if hit_rate >= 0.8:
            score = 5
        elif hit_rate >= 0.5:
            score = 4
        elif hit_rate >= 0.3:
            score = 3
        elif hit_rate > 0:
            score = 2
        else:
            score = 1
    else:
        score = 3 if len(resume_skills) >= 2 else 2

    if profile.skill_focus_keywords and len(focus_hits) >= 3 and score < 5:
        score += 1
    if bonus_hits and score < 5:
        score += 1
    score = clip_score(score)

    has_sql = any(skill_match("SQL", rs) for rs in resume_skills)
    if profile is DATA_ANALYST and not has_sql:
        score = min(score, 2)
    if profile is USER_RESEARCH:
        research_skills = ["用户访谈", "问卷设计", "可用性测试", "定性研究", "定量研究"]
        if not any(any(skill_match(k, rs) for rs in resume_skills) for k in research_skills):
            score = min(score, 3)

    reason = "核心技能覆盖较好，具备推进岗位工作的基础能力。" if score >= 4 else "技能证据仍有缺口，建议重点追问 AI 产品工具链与方法论实操。"
    if profile is DATA_ANALYST and score <= 3:
        reason = "数据岗位关键技能仍有缺口，建议重点追问 SQL、指标体系与分析落地能力。"
    if profile is USER_RESEARCH and score <= 3:
        reason = "研究岗位方法技能证据不足，建议重点追问访谈、问卷与可用性测试实操。"
    if profile is GENERAL_PM and score <= 3:
        reason = "产品岗位关键方法技能证据不足，建议重点核验需求分析、PRD与原型能力。"

    evidence = [
        f"JD 必备技能命中：{len(required_hits)}/{len(required)}",
        f"命中必备技能：{required_hits or '无'}",
        f"命中加分技能：{bonus_hits or '无'}",
        f"模板重点技能命中：{focus_hits or '无'}",
        f"SQL 证据：{'有' if has_sql else '无'}",
    ]
    return {
        "score": score,
        "reason": reason,
        "evidence": evidence,
        "meta": {
            "required_hits": required_hits,
            "required_total": len(required),
            "bonus_hits": bonus_hits,
            "has_sql": has_sql,
        },
    }


def _score_expression(parsed_resume: dict[str, Any]) -> dict[str, Any]:
    education_ok = bool(parsed_resume.get("education"))
    experience_ok = bool(parsed_resume.get("internships") or parsed_resume.get("projects"))
    skills_ok = bool(parsed_resume.get("skills"))
    fragments = (parsed_resume.get("internships") or []) + (parsed_resume.get("projects") or [])
    time_hits = sum(1 for f in fragments if f.get("time_found"))
    action_hits = sum(1 for f in fragments if f.get("action_keywords"))
    result_hits = sum(1 for f in fragments if f.get("result_keywords"))

    present = sum([education_ok, experience_ok, skills_ok])
    score = 2 if present <= 1 else 3 if present == 2 else 4
    if time_hits >= 1 and action_hits >= 1 and result_hits >= 1 and score < 5:
        score += 1
    score = clip_score(score)

    evidence = [
        f"结构完整度：教育({education_ok})/经历({experience_ok})/技能({skills_ok})",
        f"经历片段信号：时间({time_hits})/动作({action_hits})/结果({result_hits})",
    ]
    if fragments:
        evidence.append(f"原文片段：{snippet(fragments[0].get('raw_text', ''))}")
    reason = "简历结构和表达完整度较好。" if score >= 4 else "表达完整度一般，存在信息缺口，建议补充核验。"
    return {"score": score, "reason": reason, "evidence": evidence, "meta": {}}


def _score_overall(base: dict[str, int], details: dict[str, dict[str, Any]], config: ScoringConfig) -> dict[str, Any]:
    profile = config.profile
    weights = config.weights
    weighted_sum = sum(base[dim] * float(weights.get(dim, 1.0)) for dim in BASE_DIMENSIONS)
    weight_total = sum(float(weights.get(dim, 1.0)) for dim in BASE_DIMENSIONS)
    # round() is Python's banker's rounding, as in the original scorer.
    average = round(weighted_sum / weight_total) if weight_total else round(sum(base.values()) / len(base))
    score = clip_score(average)

    exp_score = base["experience"]
    skill_score = base["skills"]
    low_count = sum(1 for value in base.values() if value <= 2)
    caps: list[str] = []
    if exp_score <= 2 or skill_score <= 2:
        score = min(score, 3)
    if low_count >= 2:
        score = min(score, 2)
    if not (exp_score >= 4 and skill_score >= 4):
        score = min(score, 4)

    exp_meta = details["experience"].get("meta") or {}
    skill_meta = details["skills"].get("meta") or {}
    if profile is AI_PM and not exp_meta.get("has_ai_or_method", False):
        score = min(score, 3)
    if profile is DATA_ANALYST:
        if not skill_meta.get("has_sql", False):
            score = min(score, 3)
            caps.append("硬门槛触发：缺少 SQL 证据，综合推荐上限下调。")
        if not exp_meta.get("has_data_project_support", False):
            score = min(score, 3)
            caps.append("硬门槛触发：缺少数据项目/实习支撑，综合推荐上限下调。")
    if profile is USER_RESEARCH:
        if not exp_meta.get("has_research_project_support", False):
            score = min(score, 3)
            caps.append("硬门槛触发：缺少研究项目支撑，综合推荐上限下调。")
        if exp_meta.get("market_activity_only", False):
            score = min(score, 3)
            caps.append("硬门槛触发：市场活动经验不能直接等同用户研究经验。")

    thresholds = config.thresholds
    if (
        exp_score < thresholds["min_experience"]
        or skill_score < thresholds["min_skill"]
        or base["expression"] < thresholds["min_expression"]
    ):
        score = min(score, 3)
        caps.append("岗位最低分门槛触发：综合推荐上限下调。")

    gate_checks = {
        "require_sql": not skill_meta.get("has_sql", False),
        "require_data_project_support": not exp_meta.get("has_data_project_support", False),
        "require_research_project_support": not exp_meta.get("has_research_project_support", False),
        "market_activity_not_equal_research": bool(exp_meta.get("market_activity_only", False)),
        "require_pm_project_support": not exp_meta.get("has_pm_project_support", False),
        "require_prd_or_prototype": not exp_meta.get("has_prd_or_prototype", False),
    }
    for gate, triggered in gate_checks.items():
        if config.hard_gates.get(gate) and triggered:
            score = min(score, 3)
            caps.append(f"硬门槛触发：{HARD_GATES[gate]}。")

    if low_count >= 2:
        reason = "前四项中低分维度较多，综合推荐度需严格受限。"
    elif exp_score <= 2 or skill_score <= 2:
        reason = "经历或技能存在关键短板，综合推荐度上限下调。"
    elif clip_score(score) >= 4:
        reason = "前四项整体较强，综合匹配度较高。"
    else:
        reason = "综合匹配度中等，建议人工复核后决策。"

    strengths = [SHORT_LABELS[dim] for dim in BASE_DIMENSIONS if base[dim] >= 4]
    evidence = [
        "前四项分数：" + " / ".join(f"{SHORT_LABELS[dim]} {base[dim]}" for dim in BASE_DIMENSIONS),
        f"弱项数量(<=2)：{low_count}，经历={exp_score}，技能={skill_score}",
        f"优势维度：{'、'.join(strengths) if strengths else '暂无明显优势'}",
        *dict.fromkeys(caps),
        f"岗位评分模板：{profile.name}",
    ]
    if config.risk_focus:
        evidence.append(f"岗位风险关注点：{', '.join(config.risk_focus[:3])}")
    evidence.append(f"岗位自定义评分配置：{'已启用' if config.customized else '未启用（使用模板默认）'}")
    return {"score": clip_score(score), "reason": reason, "evidence": evidence, "meta": {"caps": list(dict.fromkeys(caps))}}


def score_candidate(parsed_jd: dict[str, Any], parsed_resume: dict[str, Any], config: ScoringConfig) -> dict[str, dict[str, Any]]:
    """Score one parsed resume against one parsed JD. Keys: education, experience, skills, expression, overall."""
    profile = config.profile
    details = {
        "education": _score_education(parsed_jd, parsed_resume),
        "experience": _score_experience(parsed_resume, profile),
        "skills": _score_skills(parsed_jd, parsed_resume, profile),
        "expression": _score_expression(parsed_resume),
    }
    base = {dim: details[dim]["score"] for dim in BASE_DIMENSIONS}
    details["overall"] = _score_overall(base, details, config)
    return details


def score_values(details: dict[str, dict[str, Any]]) -> dict[str, int]:
    return {dim: int(detail["score"]) for dim, detail in details.items()}
