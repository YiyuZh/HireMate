"""Rule-based JD parser.

Section blocks ("任职要求", "加分项") are read first; whole-text keyword
matching is the fallback when a block is missing. Missing fields come back
as empty strings or lists, never as errors.
"""

from __future__ import annotations

import re
from typing import Any

from .text import extract_first, extract_keywords

REQUIRED_SKILL_CANDIDATES = [
    "SQL", "Python", "Excel", "数据分析", "指标分析", "A/B 测试", "A/B测试", "PRD", "Axure", "Figma",
    "用户研究", "需求分析", "需求拆解", "LLM", "大模型", "Prompt", "跨团队协作", "沟通协作",
]
BONUS_SKILL_CANDIDATES = ["AI 产品经验", "大模型项目经验", "NLP", "机器学习", "竞赛获奖", "英文文档", "英语", "创业经历"]
COMPETENCY_CANDIDATES = [
    "产品思维", "结构化思维", "逻辑能力", "沟通能力", "学习能力", "执行力", "自驱力", "责任心", "团队协作", "抗压能力",
]
_COMMON_HEADERS = ["岗位职责", "职责描述", "任职要求", "岗位要求", "职位要求", "加分项", "优先条件", "学历要求", "专业要求", "实习要求"]


def _clean_text(text: str) -> str:
    raw = (text or "").replace("\r\n", "\n").replace("\r", "\n")
    lines = [re.sub(r"[\t ]+", " ", line).strip() for line in raw.split("\n")]
    return "\n".join(lines).strip()


def _section_block(text: str, header_keywords: list[str]) -> str:
    """Text from the first header line to the next common header (inline "标题：内容" supported)."""
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    start = next((i for i, line in enumerate(lines) if any(k in line for k in header_keywords)), -1)
    if start == -1:
        return ""

    block: list[str] = []
    inline = re.split(r"[：:]", lines[start], maxsplit=1)
    if len(inline) == 2 and inline[1].strip():
        block.append(inline[1].strip())
    for line in lines[start + 1:]:
        if any(h in line for h in _COMMON_HEADERS) and not any(k in line for k in header_keywords):
            break
        block.append(line)
    return "\n".join(block).strip()


def parse_jd(jd_text: str) -> dict[str, Any]:
    text = _clean_text(jd_text)

    job_title = extract_first(
        text,
        [
            r"(?:职位名称|岗位名称|招聘岗位|岗位)\s*[：:]\s*(.+?)(?=(?:学历要求|学历|岗位职责|任职要求|加分项|实习要求)\s*[：:]|$)",
            r"(AI\s*产品经理\s*实习生)",
            r"(产品经理\s*实习生)",
        ],
    )
    degree_requirement = extract_first(
        text,
        [
            r"(?:学历要求|学历)\s*[：:]\s*([^。；;\n]+)",
            r"(本科及以上|硕士及以上|本科以上|硕士以上|本科|硕士)",
        ],
    )
    major_preference = extract_first(
        text,
        [
            r"(?:专业要求|专业优先|专业背景)\s*[：:]\s*([^。；;\n]+)",
            r"((?:计算机|软件工程|人工智能|数据科学|统计学|信息管理(?:与信息系统)?)[^。；;\n]*相关专业)",
        ],
    )

    required_block = _section_block(text, ["任职要求", "岗位要求", "职位要求"])
    bonus_block = _section_block(text, ["加分项", "优先条件"])
    required_skills = extract_keywords(required_block or text, REQUIRED_SKILL_CANDIDATES)
    bonus_skills = extract_keywords(bonus_block or text, BONUS_SKILL_CANDIDATES)
    if required_block and bonus_block:
        required_skills = [skill for skill in required_skills if skill not in bonus_skills]

    internship_requirement = extract_first(
        text,
        [
            r"(?:实习要求|实习时长|到岗要求|每周到岗|到岗天数)\s*[：:]\s*([^。；;\n]+)",
            r"(每周\s*\d+\s*天[^。；;\n]*)",
            r"(连续\s*\d+\s*(?:个月|月)[^。；;\n]*)",
        ],
    )

    return {
        "job_title": job_title,
        "degree_requirement": degree_requirement,
        "major_preference": major_preference,
        "required_skills": required_skills,
        "bonus_skills": bonus_skills,
        "internship_requirement": internship_requirement,
        "competency_requirements": extract_keywords(text, COMPETENCY_CANDIDATES),
    }
