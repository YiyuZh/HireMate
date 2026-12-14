import {
  HUMAN_DECISION_MAP,
  RISK_LEVEL_META,
  RULE_DECISION_META,
} from "../lib/constants";

export function RuleDecisionBadge({ decision, compact = false }) {
  const meta = RULE_DECISION_META[decision] || {
    label: decision || "未知",
    short: decision || "未知",
    badgeClass: "bg-paper-subtle text-ink-secondary border-line",
  };
  return (
    <span
      className={`inline-flex items-center rounded border px-2 py-0.5 text-[12px] font-medium leading-tight whitespace-nowrap ${meta.badgeClass}`}
    >
      {compact ? meta.short : meta.label}
    </span>
  );
}

export function RiskBadge({ level }) {
  const meta = RISK_LEVEL_META[level] || {
    label: level || "未知风险",
    badgeClass: "bg-paper-subtle text-ink-secondary border-line",
  };
  return (
    <span
      className={`inline-flex items-center rounded border px-2 py-0.5 text-[12px] font-medium leading-tight whitespace-nowrap ${meta.badgeClass}`}
    >
      {meta.label}
    </span>
  );
}

export function HumanDecisionBadge({ decision }) {
  const meta = HUMAN_DECISION_MAP[decision] || HUMAN_DECISION_MAP.pending;
  return (
    <span
      className={`inline-flex items-center rounded border px-2 py-0.5 text-[12px] font-medium leading-tight whitespace-nowrap ${meta.badgeClass}`}
    >
      {meta.label}
    </span>
  );
}

export function ScoreTicks({ score, size = "md" }) {
  const numeric = Math.max(0, Math.min(5, Number(score) || 0));
  const fillClass =
    numeric >= 4
      ? "bg-pass-ink"
      : numeric === 3
        ? "bg-review-ink"
        : "bg-reject-ink";
  const barHeight = size === "sm" ? "h-1.5 w-3.5" : "h-2 w-5";

  return (
    <div
      className="inline-flex items-center gap-1"
      role="img"
      aria-label={`评分 ${numeric} / 5`}
    >
      {[1, 2, 3, 4, 5].map((step) => (
        <span
          key={step}
          className={`${barHeight} rounded-[2px] ${
            step <= numeric ? fillClass : "bg-line"
          }`}
        />
      ))}
    </div>
  );
}
