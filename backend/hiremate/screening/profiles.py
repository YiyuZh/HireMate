"""Role templates and per-job scoring configuration.

A template decides which keywords count as "role-relevant" evidence, the
default dimension weights and the hard gates. A job can override weights,
thresholds, hard gates and risk focus; everything else comes from the template.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

BASE_DIMENSIONS: tuple[str, ...] = ("education", "experience", "skills", "expression")
ALL_DIMENSIONS: tuple[str, ...] = (*BASE_DIMENSIONS, "overall")

DIMENSION_LABELS: dict[str, str] = {
    "education": "教育背景匹配度",
    "experience": "相关经历匹配度",
    "skills": "技能匹配度",
    "expression": "表达完整度",
    "overall": "综合推荐度",
}
SHORT_LABELS: dict[str, str] = {
    "education": "教育",
    "experience": "经历",
    "skills": "技能",
    "expression": "表达",
    "overall": "综合",
}

DEFAULT_WEIGHTS: dict[str, float] = {dim: 0.25 for dim in BASE_DIMENSIONS}
DEFAULT_THRESHOLDS: dict[str, int] = {
    "pass_line": 4,
    "review_line": 3,
    "min_experience": 2,
    "min_skill": 2,
    "min_expression": 2,
}
HARD_GATES: dict[str, str] = {
    "require_sql": "缺少 SQL 证据",
    "require_data_project_support": "缺少数据项目/实习支撑",
    "require_research_project_support": "缺少研究项目支撑",
    "market_activity_not_equal_research": "市场活动经验不能直接等同用户研究经验",
    "require_pm_project_support": "缺少产品项目/实习支撑",
    "require_prd_or_prototype": "缺少 PRD/原型交付证据",
}

_WEIGHT_TOLERANCE = 1e-6


@dataclass(frozen=True)
class RoleProfile:
    key: str
    name: str
    signals: tuple[str, ...] = ()
    skill_focus_keywords: tuple[str, ...] = ()
    experience_ai_keywords: tuple[str, ...] = ()
    experience_method_keywords: tuple[str, ...] = ()
    experience_eval_keywords: tuple[str, ...] = ()
    experience_core_keywords: tuple[str, ...] = ()
    experience_output_keywords: tuple[str, ...] = ()
    hard_cap_when_generic_only: int = 3
    weights: dict[str, float] | None = None
    hard_gates: dict[str, bool] = field(default_factory=dict)
    risk_focus: tuple[str, ...] = ()

    def to_public(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "name": self.name,
            "weights": dict(self.weights or DEFAULT_WEIGHTS),
            "thresholds": dict(DEFAULT_THRESHOLDS),
            "hard_gates": dict(self.hard_gates),
            "risk_focus": list(self.risk_focus),
        }


AI_PM = RoleProfile(
    key="ai_pm",
    name="AI产品经理 / 大模型产品经理",
    signals=("ai产品", "大模型", "llm", "aigc", "agent", "rag", "prompt", "知识库"),
    skill_focus_keywords=(
        "大模型", "llm", "prompt", "rag", "agent", "知识库", "模型评估", "数据分析", "prd", "原型", "用户研究",
    ),
    experience_ai_keywords=("大模型", "llm", "aigc", "agent", "rag", "prompt", "知识库"),
    experience_method_keywords=(
        "需求分析", "需求拆解", "prd", "产品方案", "原型", "原型设计", "用户研究", "用户访谈", "竞品分析",
    ),
    experience_eval_keywords=("模型评估", "评估", "数据分析", "迭代", "优化", "实验", "ab测试", "a/b测试", "上线复盘"),
    experience_core_keywords=(
        "需求分析", "需求拆解", "prd", "需求文档", "原型", "竞品", "用户研究", "用户访谈", "ab测试", "a/b测试",
        "上线", "复盘", "模型评估", "prompt", "rag", "agent",
    ),
    experience_output_keywords=("prd", "需求文档", "原型", "产品方案", "策略", "评估报告", "复盘", "分析结论", "方案"),
)

GENERAL_PM = RoleProfile(
    key="general_pm",
    name="通用产品经理 / 用户产品经理",
    signals=("产品经理", "用户产品", "prd", "原型", "竞品分析", "需求分析", "用户研究"),
    skill_focus_keywords=("需求分析", "用户需求", "prd", "需求文档", "原型", "axure", "figma", "用户研究", "竞品分析", "数据分析"),
    experience_method_keywords=("需求分析", "prd", "原型", "用户研究", "用户访谈", "竞品", "产品方案", "需求拆解"),
    experience_eval_keywords=("数据分析", "指标", "转化", "留存", "复盘", "迭代", "优化", "ab测试", "a/b测试", "上线复盘"),
    experience_core_keywords=(
        "需求分析", "需求拆解", "prd", "需求文档", "原型", "竞品", "竞品分析", "用户研究", "用户访谈", "ab测试",
        "a/b测试", "上线", "复盘", "产品方案",
    ),
    experience_output_keywords=("prd", "需求文档", "原型", "产品方案", "流程图", "竞品分析", "复盘", "策略", "方案"),
    weights={"education": 0.18, "experience": 0.36, "skills": 0.30, "expression": 0.16},
    hard_gates={"require_pm_project_support": True, "require_prd_or_prototype": True},
    risk_focus=("产品方法证据不足", "缺少可落地产品项目支撑", "数据意识与复盘能力偏弱"),
)

DATA_ANALYST = RoleProfile(
    key="data_analyst",
    name="数据分析师 / 数据分析实习生",
    signals=("数据分析师", "数据分析实习生", "数据分析", "指标体系", "a/b测试", "ab测试", "报表", "可视化"),
    skill_focus_keywords=("sql", "python", "excel", "指标体系", "a/b测试", "ab测试", "数据分析", "报表", "可视化"),
    experience_method_keywords=(
        "数据分析", "业务分析", "sql", "python", "指标体系", "报表", "可视化", "ab测试", "a/b测试", "分析报告",
    ),
    experience_eval_keywords=("分析", "结论", "洞察", "优化", "迭代", "指标", "实验", "业务结论"),
    experience_core_keywords=(
        "sql", "python", "数据分析", "业务分析", "指标", "指标体系", "报表", "看板", "可视化", "ab测试", "a/b测试",
        "实验", "分析报告", "业务结论",
    ),
    experience_output_keywords=("分析报告", "报表", "看板", "可视化", "洞察", "结论", "指标体系", "复盘"),
    weights={"education": 0.16, "experience": 0.34, "skills": 0.34, "expression": 0.16},
    hard_gates={"require_sql": True, "require_data_project_support": True},
    risk_focus=("技能缺少项目支撑", "指标分析经验不足", "数据结论表达空泛"),
)

USER_RESEARCH = RoleProfile(
    key="user_research",
    name="用户研究分析师",
    signals=("用户研究", "研究分析师", "用户访谈", "问卷设计", "可用性测试", "研究洞察", "研究报告"),
    skill_focus_keywords=("定性研究", "定量研究", "用户访谈", "问卷设计", "可用性测试", "洞察提炼", "研究报告", "研究项目"),
    experience_method_keywords=(
        "定性研究", "定量研究", "用户访谈", "访谈提纲", "问卷设计", "问卷", "可用性测试", "可用性", "用户研究", "研究方案",
    ),
    experience_eval_keywords=("洞察", "研究结论", "建议", "研究报告", "分析", "样本", "方法", "洞察输出"),
    experience_core_keywords=(
        "用户访谈", "访谈", "访谈提纲", "问卷", "问卷设计", "可用性测试", "定性研究", "定量研究", "用户研究", "研究方案", "样本",
    ),
    experience_output_keywords=("研究报告", "洞察", "研究结论", "建议", "访谈纪要", "问卷结果", "可用性测试报告"),
    weights={"education": 0.14, "experience": 0.36, "skills": 0.30, "expression": 0.20},
    hard_gates={"require_research_project_support": True, "market_activity_not_equal_research": True},
    risk_focus=("方法论证据不足", "研究经历过于空泛", "缺少可验证研究产出"),
)

DEFAULT = RoleProfile(
    key="default",
    name="通用岗位模板",
    experience_method_keywords=("需求分析", "prd", "原型", "用户研究"),
    experience_eval_keywords=("数据分析", "优化", "迭代", "ab测试", "a/b测试"),
    experience_core_keywords=("需求分析", "prd", "原型", "用户研究", "数据分析", "sql", "访谈", "问卷"),
    experience_output_keywords=("文档", "报告", "方案", "结论", "洞察"),
)

PROFILES: dict[str, RoleProfile] = {p.key: p for p in (AI_PM, GENERAL_PM, DATA_ANALYST, USER_RESEARCH, DEFAULT)}
_DETECTION_ORDER = (AI_PM, GENERAL_PM, DATA_ANALYST, USER_RESEARCH)


def get_profile(key_or_name: str | None) -> RoleProfile:
    """Look a template up by key ("data_analyst") or by its display name."""
    value = (key_or_name or "").strip()
    if value in PROFILES:
        return PROFILES[value]
    for profile in PROFILES.values():
        if profile.name == value:
            return profile
    return DEFAULT


def detect_profile(parsed_jd: dict[str, Any]) -> RoleProfile:
    """Pick the template whose signals occur most often in the JD."""
    blob = " ".join(
        [
            str(parsed_jd.get("job_title") or ""),
            str(parsed_jd.get("major_preference") or ""),
            " ".join(parsed_jd.get("required_skills") or []),
            " ".join(parsed_jd.get("bonus_skills") or []),
        ]
    ).lower().replace(" ", "")
    best, best_hits = DEFAULT, 0
    for profile in _DETECTION_ORDER:
        hits = sum(1 for signal in profile.signals if signal.lower().replace(" ", "") in blob)
        if hits > best_hits:
            best, best_hits = profile, hits
    return best


def clean_weights(weights: dict[str, Any] | None, fallback: dict[str, float]) -> dict[str, float]:
    """Keep the four base dimensions; missing or invalid values come from ``fallback``; negatives become 0."""
    source = weights if isinstance(weights, dict) else {}
    cleaned: dict[str, float] = {}
    for dim in BASE_DIMENSIONS:
        raw = source.get(dim, fallback.get(dim, DEFAULT_WEIGHTS[dim]))
        try:
            cleaned[dim] = max(0.0, float(raw or 0.0))
        except (TypeError, ValueError):
            cleaned[dim] = max(0.0, float(fallback.get(dim, DEFAULT_WEIGHTS[dim]) or 0.0))
    return cleaned


def weights_sum_to_one(weights: dict[str, float]) -> bool:
    return abs(sum(weights.values()) - 1.0) <= _WEIGHT_TOLERANCE


@dataclass(frozen=True)
class ScoringConfig:
    """Everything the rules need to know about one job's scoring setup."""

    profile: RoleProfile
    weights: dict[str, float]
    thresholds: dict[str, int]
    hard_gates: dict[str, bool]
    risk_focus: tuple[str, ...]
    customized: bool

    def to_public(self) -> dict[str, Any]:
        return {
            "profile": {"key": self.profile.key, "name": self.profile.name},
            "weights": dict(self.weights),
            "thresholds": dict(self.thresholds),
            "hard_gates": dict(self.hard_gates),
            "risk_focus": list(self.risk_focus),
            "customized": self.customized,
        }


def _threshold_value(raw: Any, default: int) -> int:
    # Same rule as the old screener: a missing, zero or invalid value falls back to the default.
    try:
        return int(raw or default)
    except (TypeError, ValueError):
        return default


def resolve_config(parsed_jd: dict[str, Any], overrides: dict[str, Any] | None) -> ScoringConfig:
    """Merge job overrides over the template defaults (job > template > global defaults).

    ``overrides`` may contain ``profile`` (template key or name), ``weights``,
    ``thresholds``, ``hard_gates`` and ``risk_focus``. With no ``profile`` the
    template is detected from the JD.
    """
    cfg = overrides if isinstance(overrides, dict) else {}
    profile_key = cfg.get("profile")
    profile = get_profile(profile_key) if profile_key else detect_profile(parsed_jd)
    base_weights = dict(profile.weights or DEFAULT_WEIGHTS)

    custom_weights = cfg.get("weights") if isinstance(cfg.get("weights"), dict) else None
    weights = clean_weights(custom_weights, base_weights) if custom_weights else clean_weights(base_weights, base_weights)

    custom_thresholds = cfg.get("thresholds") if isinstance(cfg.get("thresholds"), dict) else {}
    merged_thresholds = {**DEFAULT_THRESHOLDS, **custom_thresholds}
    thresholds = {key: _threshold_value(merged_thresholds.get(key), default) for key, default in DEFAULT_THRESHOLDS.items()}

    custom_gates = cfg.get("hard_gates") if isinstance(cfg.get("hard_gates"), dict) else {}
    hard_gates = {key: bool(value) for key, value in {**profile.hard_gates, **custom_gates}.items() if key in HARD_GATES}

    custom_focus = cfg.get("risk_focus") if isinstance(cfg.get("risk_focus"), list) else None
    risk_focus = tuple(str(item) for item in custom_focus) if custom_focus is not None else profile.risk_focus

    customized = any(
        [bool(custom_weights), bool(custom_thresholds), bool(custom_gates), bool(cfg.get("risk_focus")), bool(profile_key)]
    )
    return ScoringConfig(
        profile=profile,
        weights=weights,
        thresholds=thresholds,
        hard_gates=hard_gates,
        risk_focus=risk_focus,
        customized=customized,
    )
