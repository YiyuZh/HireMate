export const DIMENSIONS = [
  { key: "education", label: "教育背景匹配度", short: "教育" },
  { key: "experience", label: "相关经历匹配度", short: "经历" },
  { key: "skills", label: "技能匹配度", short: "技能" },
  { key: "expression", label: "表达完整度", short: "表达" },
  { key: "overall", label: "综合推荐度", short: "综合" },
];

export const BASE_DIMENSION_KEYS = ["education", "experience", "skills", "expression"];

export const RULE_DECISION_META = {
  推荐进入下一轮: {
    label: "推荐进入下一轮",
    short: "推荐",
    badgeClass: "bg-pass-bg text-pass-ink border-pass-border",
  },
  建议人工复核: {
    label: "建议人工复核",
    short: "复核",
    badgeClass: "bg-review-bg text-review-ink border-review-border",
  },
  暂不推荐: {
    label: "暂不推荐",
    short: "暂不推荐",
    badgeClass: "bg-reject-bg text-reject-ink border-reject-border",
  },
};

export const RISK_LEVEL_META = {
  low: {
    label: "低风险",
    badgeClass: "bg-pass-bg text-pass-ink border-pass-border",
  },
  medium: {
    label: "中风险",
    badgeClass: "bg-review-bg text-review-ink border-review-border",
  },
  high: {
    label: "高风险",
    badgeClass: "bg-reject-bg text-reject-ink border-reject-border",
  },
};

export const HUMAN_DECISION_OPTIONS = [
  {
    value: "advance",
    label: "推进面试",
    activeClass: "bg-pass-bg text-pass-ink border-pass-border font-semibold",
    badgeClass: "bg-pass-bg text-pass-ink border-pass-border",
  },
  {
    value: "hold",
    label: "暂缓观察",
    activeClass: "bg-review-bg text-review-ink border-review-border font-semibold",
    badgeClass: "bg-review-bg text-review-ink border-review-border",
  },
  {
    value: "reject",
    label: "确认淘汰",
    activeClass: "bg-reject-bg text-reject-ink border-reject-border font-semibold",
    badgeClass: "bg-reject-bg text-reject-ink border-reject-border",
  },
  {
    value: "pending",
    label: "待终审",
    activeClass: "bg-paper-subtle text-ink-secondary border-line-strong font-medium",
    badgeClass: "bg-paper-subtle text-ink-muted border-line",
  },
];

export const HUMAN_DECISION_MAP = Object.fromEntries(
  HUMAN_DECISION_OPTIONS.map((item) => [item.value, item])
);

export const AI_ACTION_META = {
  proceed: {
    label: "建议推进",
    badgeClass: "bg-pass-bg text-pass-ink border-pass-border",
  },
  manual_review: {
    label: "建议人工复核",
    badgeClass: "bg-review-bg text-review-ink border-review-border",
  },
  hold: {
    label: "建议暂缓",
    badgeClass: "bg-reject-bg text-reject-ink border-reject-border",
  },
};

export const SUPPORT_STATUS_LABELS = {
  supported: "证据充分",
  weakly_supported: "证据偏弱",
  contradicted: "存在反证（已降级）",
  missing_evidence: "缺少直接证据",
};

export function formatShortDate(iso) {
  if (!iso) return "";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "";
  const mm = String(date.getMonth() + 1).padStart(2, "0");
  const dd = String(date.getDate()).padStart(2, "0");
  const hh = String(date.getHours()).padStart(2, "0");
  const mi = String(date.getMinutes()).padStart(2, "0");
  return `${mm}-${dd} ${hh}:${mi}`;
}
