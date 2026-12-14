"""Optional grounded AI secondary reviewer with anti-hallucination guardrails.

Design principles:
- Rule scores remain the source of truth; AI only explains, verifies evidence,
  and offers advisory review comments (never mutating scores).
- When resume parse quality is weak (`manual_first`), the reviewer abstains
  conservatively instead of fabricating advice.
- Every cited evidence ID is checked against the real evidence trace; missing
  or contradicted evidence forces a downgrade to `manual_review`.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from time import perf_counter
from typing import Any
from urllib import error as urlerror
from urllib import request as urlrequest

from .profiles import DIMENSION_LABELS

PROVIDER_DEFAULTS: dict[str, dict[str, str]] = {
    "deepseek": {
        "model": "deepseek-chat",
        "api_base": "https://api.deepseek.com/v1",
        "env_var": "DEEPSEEK_API_KEY",
    },
    "openai": {
        "model": "gpt-4o-mini",
        "api_base": "https://api.openai.com/v1",
        "env_var": "OPENAI_API_KEY",
    },
    "openai_compatible": {
        "model": "gpt-4o-mini",
        "api_base": "",
        "env_var": "OPENAI_API_KEY",
    },
    "mock": {
        "model": "mock-reviewer",
        "api_base": "",
        "env_var": "",
    },
}

ALLOWED_ACTIONS = {"proceed", "manual_review", "hold"}
ALLOWED_SUPPORT = {"supported", "weakly_supported", "contradicted", "missing_evidence"}
_JSON_BLOCK_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", flags=re.S)


@dataclass(frozen=True)
class AIReviewerConfig:
    enabled: bool = False
    provider: str = "deepseek"
    model: str = ""
    api_base: str = ""
    api_key: str = ""
    timeout_seconds: float = 25.0

    def resolved(self) -> dict[str, Any]:
        provider = (self.provider or "deepseek").strip().lower()
        defaults = PROVIDER_DEFAULTS.get(provider, PROVIDER_DEFAULTS["openai_compatible"])
        model = (self.model or "").strip() or defaults["model"]
        api_base = (self.api_base or "").strip() or os.getenv("OPENAI_BASE_URL", "").strip() or defaults["api_base"]
        api_key = (self.api_key or "").strip()
        if not api_key and defaults["env_var"]:
            api_key = os.getenv(defaults["env_var"], "").strip() or os.getenv("HIREMATE_LLM_API_KEY", "").strip()
        return {
            "enabled": self.enabled,
            "provider": provider,
            "model": model,
            "api_base": api_base.rstrip("/"),
            "api_key": api_key,
            "timeout_seconds": self.timeout_seconds,
        }


def _conservative_abstain(reason: str, abstain_reasons: list[str], *, provider: str = "", model: str = "") -> dict[str, Any]:
    return {
        "enabled": True,
        "status": "abstained",
        "provider": provider,
        "model": model,
        "review_summary": reason,
        "recommended_action": "manual_review",
        "recommended_action_detail": {
            "reason": reason,
            "support_status": "missing_evidence",
            "supporting_evidence_ids": [],
            "opposing_evidence_ids": [],
            "grounded_confidence": 0.0,
            "needs_manual_check": True,
        },
        "score_suggestions": [],
        "extra_questions": [],
        "abstain_reasons": list(dict.fromkeys(abstain_reasons)),
    }


def validate_grounded_output(
    raw_output: dict[str, Any],
    *,
    evidence_trace: list[dict[str, Any]],
) -> dict[str, Any]:
    """Enforce evidence-grounding guardrails on any LLM or mock review payload."""
    valid_ids = {str(item.get("evidence_id") or "") for item in evidence_trace if item.get("evidence_id")}
    abstain_reasons: list[str] = [str(r) for r in (raw_output.get("abstain_reasons") or []) if r]

    action = str(raw_output.get("recommended_action") or "manual_review").strip().lower()
    if action not in ALLOWED_ACTIONS:
        action = "manual_review"

    raw_detail = raw_output.get("recommended_action_detail")
    detail = dict(raw_detail) if isinstance(raw_detail, dict) else {}
    sup_ids = [eid for eid in (detail.get("supporting_evidence_ids") or []) if eid in valid_ids]
    opp_ids = [eid for eid in (detail.get("opposing_evidence_ids") or []) if eid in valid_ids]
    support_status = str(detail.get("support_status") or "").strip().lower()
    if support_status not in ALLOWED_SUPPORT:
        support_status = "supported" if sup_ids else "missing_evidence"
    needs_manual = bool(detail.get("needs_manual_check", False))
    try:
        confidence = max(0.0, min(1.0, float(detail.get("grounded_confidence") or 0.0)))
    except (TypeError, ValueError):
        confidence = 0.0

    if opp_ids:
        support_status = "contradicted"
        action = "manual_review"
        needs_manual = True
        confidence = min(confidence, 0.5)
        abstain_reasons.append("counter_evidence_present")
    elif not sup_ids:
        support_status = "missing_evidence"
        if action == "proceed":
            action = "manual_review"
        needs_manual = True
        confidence = 0.0
        abstain_reasons.append("missing_evidence")

    validated_suggestions: list[dict[str, Any]] = []
    for item in raw_output.get("score_suggestions") or []:
        if not isinstance(item, dict):
            continue
        dim = str(item.get("dimension") or "").strip()
        if dim not in DIMENSION_LABELS:
            continue
        try:
            delta = max(-1, min(1, int(item.get("suggested_delta") or 0)))
        except (TypeError, ValueError):
            delta = 0
        s_ids = [eid for eid in (item.get("supporting_evidence_ids") or []) if eid in valid_ids]
        o_ids = [eid for eid in (item.get("opposing_evidence_ids") or []) if eid in valid_ids]
        s_status = str(item.get("support_status") or "").strip().lower()
        if s_status not in ALLOWED_SUPPORT:
            s_status = "supported" if s_ids else "missing_evidence"
        s_manual = bool(item.get("needs_manual_check", False))

        if o_ids:
            delta = 0
            s_status = "contradicted"
            s_manual = True
            abstain_reasons.append("counter_evidence_present")
        elif delta != 0 and not s_ids:
            delta = 0
            s_status = "missing_evidence"
            s_manual = True
            abstain_reasons.append("ungrounded_score_suggestion")

        validated_suggestions.append(
            {
                "dimension": dim,
                "label": DIMENSION_LABELS[dim],
                "suggested_delta": delta,
                "reason": str(item.get("reason") or "").strip(),
                "support_status": s_status,
                "supporting_evidence_ids": s_ids,
                "opposing_evidence_ids": o_ids,
                "needs_manual_check": s_manual,
            }
        )

    extra_questions = [str(q).strip() for q in (raw_output.get("extra_questions") or []) if str(q).strip()][:3]
    return {
        "enabled": True,
        "status": str(raw_output.get("status") or "ok"),
        "provider": str(raw_output.get("provider") or ""),
        "model": str(raw_output.get("model") or ""),
        "review_summary": str(raw_output.get("review_summary") or "").strip(),
        "recommended_action": action,
        "recommended_action_detail": {
            "reason": str(detail.get("reason") or raw_output.get("review_summary") or "").strip(),
            "support_status": support_status,
            "supporting_evidence_ids": sup_ids,
            "opposing_evidence_ids": opp_ids,
            "grounded_confidence": round(confidence, 2),
            "needs_manual_check": needs_manual,
        },
        "score_suggestions": validated_suggestions,
        "extra_questions": extra_questions,
        "abstain_reasons": list(dict.fromkeys(abstain_reasons)),
    }


def _mock_review(
    *,
    decision_result: str,
    scores: dict[str, dict[str, Any]],
    risk: dict[str, Any],
    evidence_trace: list[dict[str, Any]],
) -> dict[str, Any]:
    ev_ids = [item["evidence_id"] for item in evidence_trace[:2] if item.get("evidence_id")]
    if decision_result == "推荐进入下一轮" and risk.get("level") == "low" and ev_ids:
        action = "proceed"
        summary = "规则评分与简历证据一致，关键经历与技能有明确原文支撑，建议进入面试环节。"
        confidence = 0.84
        needs_manual = False
    elif decision_result == "暂不推荐":
        action = "hold"
        summary = "当前简历在核心经历或必备技能上存在明显缺口，规则结论合理，建议暂缓推进。"
        confidence = 0.78
        needs_manual = False
    else:
        action = "manual_review"
        summary = "候选人具备部分匹配信号但存在待核验风险点，建议 HR 结合原文证据人工复核。"
        confidence = 0.65
        needs_manual = True

    overall_score = int((scores.get("overall") or {}).get("score", 1))
    return {
        "status": "ok",
        "provider": "mock",
        "model": "mock-reviewer",
        "review_summary": f"{summary}（规则综合分 {overall_score}/5）",
        "recommended_action": action,
        "recommended_action_detail": {
            "reason": summary,
            "support_status": "supported" if ev_ids else "missing_evidence",
            "supporting_evidence_ids": ev_ids,
            "opposing_evidence_ids": [],
            "grounded_confidence": confidence if ev_ids else 0.0,
            "needs_manual_check": needs_manual or not ev_ids,
        },
        "score_suggestions": [],
        "extra_questions": [
            "结合简历中提到的代表项目，说明你在其中的独立决策与量化产出。"
        ] if ev_ids else [],
        "abstain_reasons": [],
    }


def _parse_json_response(content: str) -> dict[str, Any]:
    text = (content or "").strip()
    block = _JSON_BLOCK_RE.search(text)
    if block:
        text = block.group(1)
    parsed = json.loads(text)
    if not isinstance(parsed, dict):
        raise ValueError("AI 返回结果不是 JSON 对象")
    return parsed


def _call_openai_compatible(
    *,
    api_base: str,
    api_key: str,
    model: str,
    messages: list[dict[str, str]],
    timeout_seconds: float,
    max_tokens: int = 800,
) -> dict[str, Any]:
    url = f"{api_base.rstrip('/')}/chat/completions"
    payload = {
        "model": model,
        "messages": messages,
        "temperature": 0.2,
        "max_tokens": max_tokens,
    }
    body = json.dumps(payload).encode("utf-8")
    req = urlrequest.Request(
        url,
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    try:
        with urlrequest.urlopen(req, timeout=timeout_seconds) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urlerror.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:300]
        raise RuntimeError(f"HTTP {exc.code}: {detail}") from exc
    except urlerror.URLError as exc:
        raise RuntimeError(f"网络请求失败：{exc.reason}") from exc


def run_ai_review(
    *,
    config: AIReviewerConfig,
    parsed_jd: dict[str, Any],
    parsed_resume: dict[str, Any],
    scores: dict[str, dict[str, Any]],
    risk: dict[str, Any],
    decision: dict[str, Any],
    evidence_trace: list[dict[str, Any]],
    parse_quality: str = "ok",
    can_evaluate: bool = True,
) -> dict[str, Any]:
    """Run optional AI secondary review with strict grounding and abstention gates."""
    resolved = config.resolved()
    if not resolved["enabled"]:
        return {
            "enabled": False,
            "status": "disabled",
            "provider": resolved["provider"],
            "model": resolved["model"],
            "review_summary": "未启用 AI 复核，当前展示纯规则评分结果。",
            "recommended_action": "manual_review",
            "recommended_action_detail": {
                "reason": "未启用 AI 复核",
                "support_status": "missing_evidence",
                "supporting_evidence_ids": [],
                "opposing_evidence_ids": [],
                "grounded_confidence": 0.0,
                "needs_manual_check": False,
            },
            "score_suggestions": [],
            "extra_questions": [],
            "abstain_reasons": [],
        }

    # Gate 1: weak OCR / missing evidence -> conservative abstention (`manual_first`)
    if not can_evaluate or parse_quality != "ok" or not evidence_trace:
        reasons = ["manual_first"]
        if parse_quality != "ok":
            reasons.append("weak_text")
        if not evidence_trace:
            reasons.append("missing_evidence")
        return _conservative_abstain(
            "简历文本质量偏弱或缺少可引用证据，AI 复核触发保守拒答，请人工核对原件。",
            reasons,
            provider=resolved["provider"],
            model=resolved["model"],
        )

    if resolved["provider"] == "mock":
        raw = _mock_review(
            decision_result=decision.get("result", ""),
            scores=scores,
            risk=risk,
            evidence_trace=evidence_trace,
        )
        return validate_grounded_output(raw, evidence_trace=evidence_trace)

    if not resolved["api_key"]:
        return _conservative_abstain(
            f"未配置 {resolved['provider']} 的 API Key，已回退为规则评分并保留人工复核提示。",
            ["missing_api_key"],
            provider=resolved["provider"],
            model=resolved["model"],
        )
    if not resolved["api_base"]:
        return _conservative_abstain(
            "未配置模型服务 API Base URL，无法发起 AI 复核。",
            ["missing_api_base"],
            provider=resolved["provider"],
            model=resolved["model"],
        )

    compact_scores = {
        dim: {"score": detail.get("score"), "reason": detail.get("reason")}
        for dim, detail in scores.items()
    }
    system_prompt = (
        "你是严谨的招聘初筛 AI 复核助手。规则引擎已经给出五维评分和初筛结论，你不能修改规则分数，"
        "只能基于给定的 evidence_trace 做事实复核、总结建议和补充追问。禁止编造简历中不存在的经历或 evidence_id。"
        "严格输出 JSON 对象，包含字段：review_summary (string), recommended_action ('proceed'|'manual_review'|'hold'), "
        "recommended_action_detail ({reason, support_status, supporting_evidence_ids, opposing_evidence_ids, grounded_confidence, needs_manual_check}), "
        "score_suggestions (array, 可为空；每项含 dimension, suggested_delta(-1/0/1), reason, support_status, supporting_evidence_ids, opposing_evidence_ids, needs_manual_check), "
        "extra_questions (array of 1-3 Chinese strings)。"
    )
    user_payload = {
        "job_title": parsed_jd.get("job_title"),
        "required_skills": parsed_jd.get("required_skills"),
        "candidate_name": parsed_resume.get("name"),
        "rule_scores": compact_scores,
        "risk": risk,
        "rule_decision": decision.get("result"),
        "rule_reasons": decision.get("reasons"),
        "evidence_trace": evidence_trace,
    }
    try:
        response = _call_openai_compatible(
            api_base=resolved["api_base"],
            api_key=resolved["api_key"],
            model=resolved["model"],
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)},
            ],
            timeout_seconds=resolved["timeout_seconds"],
        )
        content = response["choices"][0]["message"]["content"]
        parsed = _parse_json_response(content)
        parsed["provider"] = resolved["provider"]
        parsed["model"] = resolved["model"]
        parsed["status"] = "ok"
        return validate_grounded_output(parsed, evidence_trace=evidence_trace)
    except Exception as exc:
        return _conservative_abstain(
            f"AI 复核调用失败（{exc}），已保留规则评分结果供人工复核。",
            ["provider_error"],
            provider=resolved["provider"],
            model=resolved["model"],
        )


def check_ai_connection(config: AIReviewerConfig) -> dict[str, Any]:
    """Verify LLM endpoint connectivity without leaking secrets."""
    resolved = config.resolved()
    start = perf_counter()
    if resolved["provider"] == "mock":
        return {
            "ok": True,
            "provider": "mock",
            "model": resolved["model"],
            "latency_ms": int((perf_counter() - start) * 1000),
            "message": "Mock 复核引擎已就绪（本地规则验证模式）。",
        }
    if not resolved["api_key"]:
        return {
            "ok": False,
            "provider": resolved["provider"],
            "model": resolved["model"],
            "latency_ms": 0,
            "message": f"未检测到 {resolved['provider']} 的 API Key，请在后端环境变量或请求中配置。",
        }
    if not resolved["api_base"]:
        return {
            "ok": False,
            "provider": resolved["provider"],
            "model": resolved["model"],
            "latency_ms": 0,
            "message": "请填写有效的 OpenAI 兼容 API Base URL。",
        }
    try:
        _call_openai_compatible(
            api_base=resolved["api_base"],
            api_key=resolved["api_key"],
            model=resolved["model"],
            messages=[{"role": "user", "content": "ping"}],
            timeout_seconds=min(resolved["timeout_seconds"], 10.0),
            max_tokens=4,
        )
        return {
            "ok": True,
            "provider": resolved["provider"],
            "model": resolved["model"],
            "latency_ms": int((perf_counter() - start) * 1000),
            "message": f"连接成功（{resolved['provider']} / {resolved['model']}）。",
        }
    except Exception as exc:
        return {
            "ok": False,
            "provider": resolved["provider"],
            "model": resolved["model"],
            "latency_ms": int((perf_counter() - start) * 1000),
            "message": f"连接失败：{exc}",
        }
