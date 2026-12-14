"""Rule-based resume parser.

Experience lines come from the "实习经历 / 项目经历" blocks first; a cautious
whole-text fallback only runs when a block is missing. Every experience line
becomes a fragment with its time / action / result / role signals, which the
scorer and the risk rules read.
"""

from __future__ import annotations

import re
from typing import Any

from .text import extract_first, extract_keywords

TIME_PATTERNS = [r"20\d{2}[./-]\d{1,2}", r"20\d{2}年\d{1,2}月", r"至今", r"\d+个月", r"\d+月"]
ACTION_KEYWORDS = ["负责", "主导", "推动", "设计", "分析", "搭建", "撰写", "上线", "优化", "协同", "拆解"]
RESULT_KEYWORDS = ["提升", "增长", "转化", "留存", "降低", "优化", "%", "完成", "落地", "结果"]
ROLE_KEYWORDS = ["产品实习生", "产品经理实习生", "PM", "产品经理", "实习生", "项目负责人"]
SKILL_KEYWORDS = [
    "SQL", "Python", "Excel", "LLM", "大模型", "Prompt", "PRD", "Axure", "Figma", "数据分析", "用户研究",
    "A/B 测试", "A/B测试", "跨团队协作",
]
EXTRA_SKILL_KEYWORDS = ["Axure", "Figma", "PRD", "原型", "交互", "用户研究", "需求分析", "数据分析", "SQL", "Python", "Excel"]
AWARD_KEYWORDS = ["奖学金", "一等奖", "二等奖", "三等奖", "竞赛", "获奖", "优秀毕业生"]
LANGUAGE_KEYWORDS = ["英语", "CET-4", "CET-6", "雅思", "托福", "英文文档", "日语"]
SECTION_TITLES = [
    "教育背景", "教育经历", "实习经历", "工作经历", "项目经历", "项目经验", "专业技能", "技能清单", "技术栈", "技能",
    "校园经历", "自我评价", "个人简介", "联系方式", "Education", "Experience", "Internship", "Project", "Skills",
]
_SPACED_TITLE_FIXUPS = [
    (re.compile(r"教\s*育\s*背\s*景"), "教育背景"),
    (re.compile(r"教\s*育\s*经\s*历"), "教育经历"),
    (re.compile(r"实\s*习\s*经\s*历"), "实习经历"),
    (re.compile(r"工\s*作\s*经\s*历"), "工作经历"),
    (re.compile(r"项\s*目\s*经\s*历"), "项目经历"),
    (re.compile(r"项\s*目\s*经\s*验"), "项目经验"),
    (re.compile(r"专\s*业\s*技\s*能"), "专业技能"),
    (re.compile(r"技\s*能\s*清\s*单"), "技能清单"),
    (re.compile(r"技\s*术\s*栈"), "技术栈"),
    (re.compile(r"校\s*园\s*经\s*历"), "校园经历"),
    (re.compile(r"自\s*我\s*评\s*价"), "自我评价"),
    (re.compile(r"个\s*人\s*简\s*介"), "个人简介"),
    (re.compile(r"联\s*系\s*方\s*式"), "联系方式"),
]
_BLOCK_HEADERS = ["教育", "实习", "工作", "项目", "技能", "技术栈", "奖项", "语言", "自我评价", "校园经历"]
_PERSONAL_NOISE = ["出生", "出生年月", "户籍", "籍贯", "年龄", "性别"]
_DATE_HIT_PATTERNS = [r"(20\d{2}年\d{1,2}月)", r"(20\d{2}[./-]\d{1,2})", r"(20\d{2}年)"]


def normalize_resume_text(text: str) -> str:
    """Repair common OCR / PDF artefacts and put every section title on its own line."""
    normalized = (text or "").replace("\r\n", "\n").replace("\r", "\n")
    normalized = re.sub(r"[\t ]+", " ", normalized).strip()
    normalized = (
        normalized.replace("—", "-").replace("–", "-").replace("‒", "-").replace("−", "-").replace("•", "·")
    )
    normalized = re.sub(r"(?<=[一-鿿])\s+(?=[一-鿿])", "", normalized)
    normalized = re.sub(r"((?:19|20)\d{2})\s*[./]\s*(\d{1,2})", r"\1.\2", normalized)
    normalized = re.sub(r"((?:19|20)\d{2})\s*年\s*(\d{1,2})\s*月?", r"\1年\2月", normalized)
    normalized = re.sub(
        r"((?:19|20)\d{2}(?:\.\d{1,2}|年\d{1,2}月?)\s*(?:-|~|—|–|至|到)\s*)((?:19|20)\d{2}(?:\.\d{1,2}|年\d{1,2}月?|至今))",
        r"\1\2",
        normalized,
    )
    normalized = re.sub(r"\s*([，。；：！？、])\s*", r"\1", normalized)
    normalized = re.sub(r"\s*([,;:])\s*", r"\1 ", normalized)
    for pattern, replacement in _SPACED_TITLE_FIXUPS:
        normalized = pattern.sub(replacement, normalized)
    for title in SECTION_TITLES:
        normalized = re.sub(rf"\s*{re.escape(title)}\s*[:：]?\s*", f"\n{title}\n", normalized, flags=re.IGNORECASE)
    normalized = re.sub(
        r"(?<!\n)((?:19|20)\d{2}(?:\.\d{1,2}|年\d{1,2}月?)\s*(?:-|~|至|到)\s*(?:至今|(?:19|20)\d{2}(?:\.\d{1,2}|年\d{1,2}月?)))",
        r"\n\1\n",
        normalized,
    )
    normalized = re.sub(r"([。；;])\s*", r"\1\n", normalized)
    normalized = re.sub(r"\n{3,}", "\n\n", normalized)
    return normalized.strip()


def _split_lines(text: str) -> list[str]:
    return [line.strip(" -•").strip() for line in text.split("\n") if line.strip()]


def _has_time(text: str) -> bool:
    return any(re.search(pattern, text) for pattern in TIME_PATTERNS)


def _section_block(text: str, header_keywords: list[str]) -> str:
    lines = _split_lines(text)
    start = next((i for i, line in enumerate(lines) if any(k in line for k in header_keywords)), -1)
    if start == -1:
        return ""
    block: list[str] = []
    for line in lines[start + 1:]:
        if any(h in line for h in _BLOCK_HEADERS) and not any(k in line for k in header_keywords):
            break
        block.append(line)
    return "\n".join(block).strip()


def build_fragment(raw_text: str) -> dict[str, Any]:
    return {
        "raw_text": raw_text,
        "time_found": _has_time(raw_text),
        "action_keywords": extract_keywords(raw_text, ACTION_KEYWORDS),
        "result_keywords": extract_keywords(raw_text, RESULT_KEYWORDS),
        "role_keywords": extract_keywords(raw_text, ROLE_KEYWORDS),
    }


def _fragments_from_block(block_text: str, kind: str) -> list[dict[str, Any]]:
    triggers = ["负责", "主导", "推动", "分析", "上线", "优化", "项目", "实习"]
    if kind == "project":
        triggers += ["PRD", "A/B", "需求"]
    fragments: list[dict[str, Any]] = []
    for line in _split_lines(block_text):
        has_trigger = any(k.lower() in line.lower() for k in triggers)
        has_signal = _has_time(line) or bool(extract_keywords(line, ACTION_KEYWORDS + RESULT_KEYWORDS + ROLE_KEYWORDS))
        if has_trigger and has_signal:
            fragments.append(build_fragment(line))
    return fragments


def _fallback_fragments(text: str, kind: str) -> list[dict[str, Any]]:
    """Cautious fallback: only sentences with a time signal plus an action or result word."""
    parts = [part.strip(" -•·") for part in re.split(r"[\n。；;]", text) if part.strip()]
    exclude = ["大学", "学院", "本科", "硕士", "博士", "社团", "学生会", "课程", "成绩"]
    include = (
        ["实习", "公司", "部门", "负责", "推动", "上线", "参与", "协作"]
        if kind == "internship"
        else ["项目", "课题", "PRD", "A/B", "需求", "方案", "调研"]
    )
    fragments: list[dict[str, Any]] = []
    for segment in parts:
        if any(word in segment for word in exclude):
            continue
        if not any(word.lower() in segment.lower() for word in include):
            continue
        if _has_time(segment) and extract_keywords(segment, ACTION_KEYWORDS + RESULT_KEYWORDS):
            fragments.append(build_fragment(segment))
    return fragments[:6]


def _range_end(line: str) -> str:
    normalized = line.replace("—", "-").replace("–", "-")
    match = re.search(
        r"(20\d{2}(?:[./-]\d{1,2}|年\d{1,2}月))\s*(?:-|~|至|到)\s*(20\d{2}(?:[./-]\d{1,2}|年\d{1,2}月)|至今)",
        normalized,
    )
    if not match or match.group(2) == "至今":
        return ""
    return match.group(2)


def _graduation_date(text: str, education_block: str) -> str:
    """Graduation date, looked up in the education block first so birth dates are not picked up."""
    if education_block:
        lines = [line for line in _split_lines(education_block) if not any(k in line for k in _PERSONAL_NOISE)]
        for line in lines:
            explicit = extract_first(line, [r"(?:预计毕业时间|预计毕业|毕业时间|毕业日期)\s*[：:]\s*([^\n，。;；]+)"])
            if explicit:
                return explicit
        for line in lines:
            if any(k in line for k in ["毕业", "预计"]):
                hit = _range_end(line) or extract_first(line, _DATE_HIT_PATTERNS)
                if hit:
                    return hit
        for line in lines:
            if any(k in line for k in ["大学", "学院", "本科", "硕士", "研究生"]):
                end = _range_end(line)
                if end:
                    return end
                if "至今" in line and not any(k in line for k in ["毕业", "预计"]):
                    continue
                hit = extract_first(line, _DATE_HIT_PATTERNS)
                if hit:
                    return hit

    explicit = extract_first(text, [r"(?:预计毕业时间|预计毕业|毕业时间|毕业日期|Graduation)\s*[：:]\s*([^\n，。;；]+)"])
    if explicit:
        return explicit

    match = re.search(r"教育背景", text)
    if match:
        window = text[match.start(): match.start() + 120]
        window = re.sub(r"出生年月[^\n]*", "", window)
        window = re.sub(r"户籍[^\n]*", "", window)
        end = _range_end(window)
        if end:
            return end
        if "至今" in window and not any(k in window for k in ["毕业", "预计"]):
            return ""
        return extract_first(window, _DATE_HIT_PATTERNS)
    return ""


def parse_resume(resume_text: str) -> dict[str, Any]:
    text = normalize_resume_text(resume_text)

    name = extract_first(text, [r"(?:姓名|Name)\s*[：:]\s*([^\n]+)", r"^([一-龥]{2,4})(?:\s|\n)"])
    education_lines = [
        line for line in _split_lines(text) if any(k in line for k in ["大学", "学院", "本科", "硕士", "研究生", "教育背景", "学历"])
    ]
    degree = extract_first(text, [r"(本科|硕士|研究生|博士|大专)"])
    major = extract_first(
        text,
        [
            r"(?:专业|Major)\s*[：:]\s*([^\n，。;；]+)",
            r"((?:计算机|软件工程|人工智能|数据科学|统计学|信息管理(?:与信息系统)?)[^\n，。;；]*)",
        ],
    )
    education_block = _section_block(text, ["教育背景", "教育经历", "Education"])

    internship_block = _section_block(text, ["实习经历", "实习", "Internship"])
    project_block = _section_block(text, ["项目经历", "项目", "Project"])
    internships = _fragments_from_block(internship_block, kind="internship")
    projects = _fragments_from_block(project_block, kind="project")
    if not internships and not internship_block:
        internships = _fallback_fragments(text, kind="internship")
    if not projects and not project_block:
        projects = _fallback_fragments(text, kind="project")

    return {
        "name": name,
        "education": "；".join(education_lines[:3]),
        "degree": degree,
        "major": major,
        "graduation_date": _graduation_date(text, education_block),
        "internships": internships,
        "projects": projects,
        "skills": extract_keywords(text, SKILL_KEYWORDS + EXTRA_SKILL_KEYWORDS),
        "awards": extract_keywords(text, AWARD_KEYWORDS),
        "languages": extract_keywords(text, LANGUAGE_KEYWORDS),
    }
