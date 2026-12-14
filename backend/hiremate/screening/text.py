"""Small text helpers shared by the rule modules."""

from __future__ import annotations

import re
from typing import Iterable, Pattern

_STRIP_CHARS = " ：:;；。,.，\n"


def norm_text(text: str | None) -> str:
    """Lower-case and drop spaces; used for keyword matching."""
    return (text or "").lower().replace(" ", "")


def extract_first(text: str, patterns: Iterable[Pattern[str] | str]) -> str:
    """Return the first regex hit (group 1 when present), or an empty string."""
    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            value = match.group(1) if match.lastindex else match.group(0)
            return value.strip(_STRIP_CHARS)
    return ""


def extract_keywords(text: str, candidates: Iterable[str]) -> list[str]:
    """Candidates that occur in ``text`` (case-insensitive), de-duplicated, in order."""
    found = [word for word in candidates if re.search(re.escape(word), text, flags=re.IGNORECASE)]
    return list(dict.fromkeys(found))


def collect_keyword_hits(normalized_text: str, keywords: Iterable[str]) -> list[str]:
    """Keywords whose normalized form occurs in already-normalized text."""
    hits: list[str] = []
    for keyword in keywords or []:
        normalized = norm_text(keyword)
        if normalized and normalized in normalized_text and keyword not in hits:
            hits.append(keyword)
    return hits


def extend_unique(target: list[str], values: Iterable[str]) -> None:
    for value in values:
        if value and value not in target:
            target.append(value)


def snippet(text: str | None, max_len: int = 45) -> str:
    raw = (text or "").strip()
    return raw if len(raw) <= max_len else raw[: max_len - 1] + "…"


def clip_score(value: int) -> int:
    return max(1, min(5, int(value)))


def yes_no(flag: bool) -> str:
    return "有" if flag else "无"


def dedupe(values: Iterable[str]) -> list[str]:
    return list(dict.fromkeys(value for value in values if value))
