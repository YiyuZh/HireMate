import { useEffect, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  Bot,
  Check,
  ChevronDown,
  ChevronRight,
  Copy,
  FileText,
  RefreshCw,
  ShieldAlert,
  Sparkles,
  Trash2,
} from "lucide-react";
import { api } from "../lib/api";
import {
  AI_ACTION_META,
  DIMENSIONS,
  HUMAN_DECISION_OPTIONS,
  SUPPORT_STATUS_LABELS,
  formatShortDate,
} from "../lib/constants";
import {
  HumanDecisionBadge,
  RiskBadge,
  RuleDecisionBadge,
  ScoreTicks,
} from "./StatusBadges";

function formatDecisionReasons(decision) {
  const rawReasons = decision?.reasons || [];
  const gating = decision?.gating;
  return rawReasons.map((reason) => {
    if (reason.startsWith("规则摘要：") && gating) {
      return `门槛对照：综合 ${gating.overall_score}/5（推进线 ≥${gating.pass_line}）· 经历 ${gating.experience_score}/5（门槛 ≥${gating.min_experience}）· 技能 ${gating.skills_score}/5（门槛 ≥${gating.min_skill}）· 表达 ${gating.expression_score}/5（门槛 ≥${gating.min_expression}）。`;
    }
    return reason;
  });
}

export default function CandidateDossier({ candidate, onDeleted }) {
  const queryClient = useQueryClient();

  const [humanDecision, setHumanDecision] = useState(candidate.human_decision || "pending");
  const [humanNote, setHumanNote] = useState(candidate.human_note || "");
  const [saveNotice, setSaveNotice] = useState("");
  const [expandedDims, setExpandedDims] = useState({});
  const [highlightedEvId, setHighlightedEvId] = useState("");
  const [showRawText, setShowRawText] = useState(false);
  const [copiedQuestions, setCopiedQuestions] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [aiProviderOverride, setAiProviderOverride] = useState("");

  useEffect(() => {
    setHumanDecision(candidate.human_decision || "pending");
    setHumanNote(candidate.human_note || "");
  }, [candidate.id, candidate.human_decision, candidate.human_note]);

  useEffect(() => {
    setSaveNotice("");
    setExpandedDims({});
    setHighlightedEvId("");
    setShowRawText(false);
    setCopiedQuestions(false);
    setConfirmDelete(false);
  }, [candidate.id]);

  const invalidateAll = () => {
    queryClient.invalidateQueries({ queryKey: ["candidates"] });
    queryClient.invalidateQueries({ queryKey: ["candidate", candidate.id] });
    queryClient.invalidateQueries({ queryKey: ["jobs"] });
  };

  const humanMutation = useMutation({
    mutationFn: (payload) => api.updateHumanDecision(candidate.id, payload),
    onSuccess: () => {
      invalidateAll();
      setSaveNotice("人工终审已保存");
      setTimeout(() => setSaveNotice(""), 2600);
    },
  });

  const aiMutation = useMutation({
    mutationFn: (provider) =>
      api.triggerAiReview(
        candidate.id,
        provider ? { enabled: true, provider } : { enabled: true }
      ),
    onSuccess: invalidateAll,
  });

  const rescoreMutation = useMutation({
    mutationFn: () => api.rescoreCandidate(candidate.id),
    onSuccess: invalidateAll,
  });

  const deleteMutation = useMutation({
    mutationFn: () => api.deleteCandidate(candidate.id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["candidates"] });
      queryClient.invalidateQueries({ queryKey: ["jobs"] });
      if (onDeleted) onDeleted(candidate.id);
    },
  });

  const scoreDetails = candidate.score_details || {};
  const decision = candidate.decision || {};
  const displayReasons = formatDecisionReasons(decision);
  const risk = candidate.risk || {};
  const interview = candidate.interview || {};
  const evidenceList = candidate.evidence || [];
  const aiReview = candidate.ai_review || {};
  const parsedResume = candidate.parsed_resume || {};

  const isDirty =
    humanDecision !== (candidate.human_decision || "pending") ||
    humanNote.trim() !== (candidate.human_note || "").trim();

  const handleSaveHuman = (e) => {
    e.preventDefault();
    humanMutation.mutate({
      human_decision: humanDecision,
      human_note: humanNote,
    });
  };

  const handleCopyQuestions = async () => {
    const questions = interview.questions || [];
    if (!questions.length) return;
    const text = questions.map((q, idx) => `${idx + 1}. ${q}`).join("\n");
    try {
      await navigator.clipboard.writeText(text);
      setCopiedQuestions(true);
      setTimeout(() => setCopiedQuestions(false), 2000);
    } catch {
      // Clipboard may be unavailable in non-HTTPS contexts
    }
  };

  const jumpToEvidence = (evId) => {
    setHighlightedEvId(evId);
    const el = document.getElementById(`dossier-ev-${evId}`);
    if (el) {
      el.scrollIntoView({ behavior: "smooth", block: "center" });
    }
    setTimeout(() => setHighlightedEvId(""), 2500);
  };

  const parseLabel =
    candidate.parse_method === "ocr"
      ? "OCR 识别"
      : candidate.file_type && candidate.file_type !== "text"
        ? `${candidate.file_type.toUpperCase()} 文本`
        : "纯文本";

  return (
    <article className="hm-sheet divide-y divide-line">
      {/* Candidate Identity Header */}
      <header className="p-5 pb-4">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="min-w-0 space-y-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="text-[22px] font-semibold tracking-[-0.02em] text-ink leading-tight">
                {candidate.candidate_name}
              </h2>
              <RuleDecisionBadge decision={candidate.rule_decision} />
              <RiskBadge level={candidate.risk_level} />
              <HumanDecisionBadge decision={candidate.human_decision} />
            </div>
            <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-[12.5px] text-ink-muted">
              <span>投递岗位：{candidate.job_title}</span>
              {parsedResume.degree && (
                <span>
                  学历/专业：{parsedResume.degree}
                  {parsedResume.major ? ` · ${parsedResume.major}` : ""}
                </span>
              )}
              <span className="inline-flex items-center gap-1">
                <FileText className="h-3.5 w-3.5" strokeWidth={1.5} />
                <span>{parseLabel}</span>
                {candidate.source_filename && (
                  <span className="font-mono text-[11.5px] text-ink-secondary">
                    ({candidate.source_filename})
                  </span>
                )}
              </span>
              {candidate.parse_quality === "weak" && (
                <span className="inline-flex items-center gap-1 text-review-ink font-medium">
                  <AlertTriangle className="h-3.5 w-3.5" strokeWidth={1.5} />
                  解析质量偏弱
                </span>
              )}
            </div>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            <div className="text-right pr-1">
              <div className="text-[11.5px] text-ink-muted">综合推荐度</div>
              <div className="text-[22px] font-semibold leading-tight text-ink tabular">
                {candidate.scores?.overall ?? 0}
                <span className="text-[13px] font-normal text-ink-muted"> / 5</span>
              </div>
            </div>
          </div>
        </div>
      </header>

      {/* Sticky Human Final Decision Bar (flat hairline band, stays pinned on scroll) */}
      <form
        onSubmit={handleSaveHuman}
        className="sticky top-[82px] lg:top-0 z-20 bg-paper-subtle/95 backdrop-blur-sm px-5 py-3 space-y-2"
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-1.5" role="group" aria-label="人工终审结论">
            <span className="text-[12.5px] font-medium text-ink-secondary mr-1">人工终审</span>
            {HUMAN_DECISION_OPTIONS.filter((opt) => opt.value !== "pending").map((opt) => {
              const active = humanDecision === opt.value;
              return (
                <button
                  key={opt.value}
                  type="button"
                  onClick={() => setHumanDecision(opt.value)}
                  className={`rounded-md border px-2.5 py-1 text-[12.5px] transition-colors ${
                    active
                      ? opt.activeClass
                      : "border-line-strong bg-paper text-ink-secondary hover:text-ink"
                  }`}
                >
                  {opt.label}
                </button>
              );
            })}
            {humanDecision !== "pending" && (
              <button
                type="button"
                onClick={() => setHumanDecision("pending")}
                className="rounded-md px-2 py-1 text-[12px] text-ink-muted hover:text-ink"
              >
                重置为待终审
              </button>
            )}
          </div>

          {candidate.human_reviewed_at && (
            <span className="text-[11.5px] text-ink-muted tabular">
              上次终审：{candidate.human_reviewed_by || "HR"} ·{" "}
              {formatShortDate(candidate.human_reviewed_at)}
            </span>
          )}
        </div>

        <div className="flex flex-col sm:flex-row gap-2">
          <input
            type="text"
            value={humanNote}
            onChange={(e) => setHumanNote(e.target.value)}
            placeholder="录入面试官/HR 终审备注（如重点追问方向、淘汰原因、到岗沟通记录）"
            className="hm-input flex-1 bg-paper py-1.5 text-[13px]"
          />
          <button
            type="submit"
            disabled={humanMutation.isPending || !isDirty}
            className="hm-btn-primary shrink-0 py-1.5"
          >
            {humanMutation.isPending ? "保存中…" : "保存终审"}
          </button>
        </div>
        {humanMutation.isError && (
          <p className="text-[12.5px] text-reject-ink">{humanMutation.error.message}</p>
        )}
        {saveNotice && (
          <p className="inline-flex items-center gap-1 text-[12.5px] font-medium text-pass-ink">
            <Check className="h-3.5 w-3.5" strokeWidth={1.5} />
            {saveNotice}
          </p>
        )}
      </form>

      {/* Section 1: Five-Dimension Rule Score Matrix */}
      <section className="p-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-[15.5px] font-semibold text-ink">五维规则评分明细</h3>
          <button
            type="button"
            onClick={() => rescoreMutation.mutate()}
            disabled={rescoreMutation.isPending}
            className="hm-btn-ghost px-2.5 py-1 text-[12.5px]"
          >
            <RefreshCw
              className={`h-3.5 w-3.5 ${rescoreMutation.isPending ? "animate-spin" : ""}`}
              strokeWidth={1.5}
            />
            <span>按当前岗位规则重算</span>
          </button>
        </div>

        <div className="divide-y divide-line border-y border-line">
          {DIMENSIONS.map(({ key, label }) => {
            const detail = scoreDetails[key] || {};
            const score = detail.score ?? candidate.scores?.[key] ?? 0;
            const evidence = detail.evidence || [];
            const isOpen = !!expandedDims[key];
            const isOverall = key === "overall";

            return (
              <div
                key={key}
                className={`py-2.5 ${isOverall ? "bg-paper-subtle/70 -mx-2 px-2" : ""}`}
              >
                <div className="grid grid-cols-1 gap-1.5 sm:grid-cols-[152px_136px_minmax(0,1fr)_auto] sm:items-center sm:gap-3">
                  <div
                    className={`text-[13.5px] ${
                      isOverall ? "font-semibold text-ink" : "font-medium text-ink"
                    }`}
                  >
                    {label}
                  </div>
                  <div className="flex items-center gap-2.5">
                    <ScoreTicks score={score} size="sm" />
                    <span className="text-[13.5px] font-semibold text-ink tabular">{score}/5</span>
                  </div>
                  <p className="text-[13px] text-ink-secondary leading-snug">
                    {detail.reason || "—"}
                  </p>
                  {evidence.length > 0 && (
                    <button
                      type="button"
                      onClick={() =>
                        setExpandedDims((prev) => ({ ...prev, [key]: !prev[key] }))
                      }
                      className="inline-flex items-center gap-0.5 text-[12px] text-ink-muted hover:text-brand justify-self-start sm:justify-self-end"
                    >
                      {isOpen ? (
                        <ChevronDown className="h-3.5 w-3.5" strokeWidth={1.5} />
                      ) : (
                        <ChevronRight className="h-3.5 w-3.5" strokeWidth={1.5} />
                      )}
                      <span className="tabular">依据 ({evidence.length})</span>
                    </button>
                  )}
                </div>

                {isOpen && evidence.length > 0 && (
                  <ul className="mt-2 space-y-1 border-l-2 border-line pl-3 text-[12.5px] text-ink-secondary">
                    {evidence.map((line, idx) => (
                      <li key={idx} className="leading-relaxed">
                        {line}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            );
          })}
        </div>
      </section>

      {/* Section 2: Conclusion Reasons & Risk Flags */}
      <section className="p-5 grid grid-cols-1 gap-6 xl:grid-cols-2">
        <div className="space-y-2">
          <h3 className="text-[15.5px] font-semibold text-ink">初筛结论依据</h3>
          <ul className="space-y-1.5 text-[13.5px] text-ink-secondary list-disc pl-5">
            {displayReasons.map((reason, idx) => (
              <li key={idx} className="leading-relaxed">
                {reason}
              </li>
            ))}
          </ul>
        </div>

        <div className="space-y-2">
          <div className="flex items-center gap-2">
            <h3 className="text-[15.5px] font-semibold text-ink">风险点核验</h3>
            <RiskBadge level={risk.level || candidate.risk_level} />
          </div>
          {risk.summary && (
            <p className="text-[13px] text-ink-muted leading-relaxed">{risk.summary}</p>
          )}
          <ul className="space-y-1.5 text-[13.5px] text-ink-secondary list-disc pl-5">
            {(risk.points || []).map((point, idx) => (
              <li key={idx} className="leading-relaxed">
                {point}
              </li>
            ))}
          </ul>
        </div>
      </section>

      {/* Section 3: Grounded Evidence Trace */}
      <section className="p-5 space-y-3">
        <div className="flex items-baseline justify-between gap-2">
          <h3 className="text-[15.5px] font-semibold text-ink">简历原文证据摘录</h3>
          <span className="text-[12px] text-ink-muted tabular">
            共 {evidenceList.length} 条可核验片段
          </span>
        </div>
        {evidenceList.length === 0 ? (
          <p className="text-[13px] text-ink-muted">
            未提取到结构化经历片段，请展开下方原始简历文本核对。
          </p>
        ) : (
          <div className="divide-y divide-line border-t border-line">
            {evidenceList.map((item) => {
              const isHighlighted = highlightedEvId === item.evidence_id;
              return (
                <div
                  key={item.evidence_id}
                  id={`dossier-ev-${item.evidence_id}`}
                  className={`py-2.5 flex flex-col gap-1 transition-colors duration-200 ${
                    isHighlighted ? "bg-brand-soft/80 -mx-2 px-2 rounded" : ""
                  }`}
                >
                  <div className="flex flex-wrap items-center gap-2 text-[12px]">
                    <span className="font-mono font-medium text-brand">{item.evidence_id}</span>
                    <span className="rounded bg-rail px-1.5 py-0.5 text-ink-secondary">
                      {item.source}
                    </span>
                    <span className="text-ink-muted">{item.tag}</span>
                  </div>
                  <p className="text-[13.5px] text-ink leading-relaxed">{item.text}</p>
                </div>
              );
            })}
          </div>
        )}
      </section>

      {/* Section 4: Optional Grounded AI Secondary Review */}
      <section className="p-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Bot className="h-4 w-4 text-brand" strokeWidth={1.5} />
            <h3 className="text-[15.5px] font-semibold text-ink">AI 证据复核（只读建议）</h3>
          </div>
          <div className="flex items-center gap-2">
            <select
              aria-label="选择 AI 复核引擎"
              value={aiProviderOverride}
              onChange={(e) => setAiProviderOverride(e.target.value)}
              className="hm-select py-1 text-[12.5px]"
            >
              <option value="">使用默认设置</option>
              <option value="mock">Mock 规则核验</option>
              <option value="deepseek">DeepSeek</option>
              <option value="openai">OpenAI</option>
            </select>
            <button
              type="button"
              onClick={() => aiMutation.mutate(aiProviderOverride)}
              disabled={aiMutation.isPending}
              className="hm-btn-secondary py-1 text-[12.5px]"
            >
              <Sparkles className="h-3.5 w-3.5" strokeWidth={1.5} />
              <span>
                {aiMutation.isPending ? "复核中…" : aiReview.enabled ? "重新复核" : "执行 AI 复核"}
              </span>
            </button>
          </div>
        </div>

        <p className="text-[12.5px] text-ink-muted">
          护栏约束：AI 仅核验原文证据并给出补充意见，不会修改五维规则分数；遇到低质量解析或证据冲突时自动保守降级为人工复核。
        </p>

        {aiMutation.isError && (
          <p className="text-[12.5px] text-reject-ink">{aiMutation.error.message}</p>
        )}

        {aiReview.enabled ? (
          <div className="space-y-2.5 pt-1">
            <div className="flex flex-wrap items-center gap-2">
              {AI_ACTION_META[aiReview.recommended_action] && (
                <span
                  className={`inline-flex items-center rounded border px-2 py-0.5 text-[12px] font-medium ${
                    AI_ACTION_META[aiReview.recommended_action].badgeClass
                  }`}
                >
                  {AI_ACTION_META[aiReview.recommended_action].label}
                </span>
              )}
              {aiReview.recommended_action_detail?.support_status && (
                <span className="inline-flex items-center rounded border border-info-border bg-info-bg px-2 py-0.5 text-[12px] text-info-ink">
                  {SUPPORT_STATUS_LABELS[aiReview.recommended_action_detail.support_status] ||
                    aiReview.recommended_action_detail.support_status}
                </span>
              )}
              {aiReview.provider && (
                <span className="font-mono text-[11.5px] text-ink-muted">
                  {aiReview.provider}/{aiReview.model}
                </span>
              )}
            </div>

            {aiReview.review_summary && (
              <p className="text-[13.5px] text-ink leading-relaxed">{aiReview.review_summary}</p>
            )}

            {(aiReview.recommended_action_detail?.supporting_evidence_ids?.length > 0 ||
              aiReview.recommended_action_detail?.opposing_evidence_ids?.length > 0) && (
              <div className="flex flex-wrap items-center gap-1.5 text-[12px]">
                <span className="text-ink-muted">引用证据：</span>
                {(aiReview.recommended_action_detail.supporting_evidence_ids || []).map((eid) => (
                  <button
                    key={eid}
                    type="button"
                    onClick={() => jumpToEvidence(eid)}
                    className="rounded border border-brand-border bg-brand-soft px-1.5 py-0.5 font-mono text-brand hover:underline"
                  >
                    {eid}
                  </button>
                ))}
                {(aiReview.recommended_action_detail.opposing_evidence_ids || []).map((eid) => (
                  <button
                    key={eid}
                    type="button"
                    onClick={() => jumpToEvidence(eid)}
                    className="rounded border border-reject-border bg-reject-bg px-1.5 py-0.5 font-mono text-reject-ink hover:underline"
                  >
                    反证 {eid}
                  </button>
                ))}
              </div>
            )}

            {aiReview.abstain_reasons?.length > 0 && (
              <div className="inline-flex items-center gap-1.5 text-[12px] text-review-ink">
                <ShieldAlert className="h-3.5 w-3.5" strokeWidth={1.5} />
                <span>触发保守护栏：{aiReview.abstain_reasons.join(" / ")}</span>
              </div>
            )}

            {aiReview.extra_questions?.length > 0 && (
              <div className="pt-1 space-y-1">
                <div className="text-[12.5px] font-medium text-ink-secondary">AI 补充追问</div>
                <ul className="list-disc pl-5 text-[13px] text-ink-secondary space-y-1">
                  {aiReview.extra_questions.map((q, idx) => (
                    <li key={idx}>{q}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        ) : (
          <p className="text-[13px] text-ink-muted">
            当前尚未对该候选人执行 AI 复核，可随时点击右上角按钮按需运行。
          </p>
        )}
      </section>

      {/* Section 5: Structured Interview Follow-Up Plan */}
      <section className="p-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-[15.5px] font-semibold text-ink">面试追问清单</h3>
          {(interview.questions || []).length > 0 && (
            <button
              type="button"
              onClick={handleCopyQuestions}
              className="hm-btn-ghost px-2.5 py-1 text-[12.5px]"
            >
              {copiedQuestions ? (
                <>
                  <Check className="h-3.5 w-3.5 text-pass-ink" strokeWidth={1.5} />
                  <span className="text-pass-ink">已复制</span>
                </>
              ) : (
                <>
                  <Copy className="h-3.5 w-3.5" strokeWidth={1.5} />
                  <span>复制全部问题</span>
                </>
              )}
            </button>
          )}
        </div>

        {interview.focus_points?.length > 0 && (
          <div className="flex flex-wrap items-center gap-1.5">
            {interview.focus_points.map((point, idx) => (
              <span
                key={idx}
                className="rounded border border-line bg-paper-subtle px-2 py-0.5 text-[12px] text-ink-secondary"
              >
                {point}
              </span>
            ))}
          </div>
        )}

        <ol className="list-decimal pl-5 space-y-1.5 text-[13.5px] text-ink leading-relaxed">
          {(interview.questions || []).map((q, idx) => (
            <li key={idx}>{q}</li>
          ))}
        </ol>
      </section>

      {/* Section 6: Raw Resume Text + Danger Action */}
      <footer className="p-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <button
            type="button"
            onClick={() => setShowRawText((v) => !v)}
            className="inline-flex items-center gap-1 text-[13px] font-medium text-ink-secondary hover:text-ink"
          >
            {showRawText ? (
              <ChevronDown className="h-4 w-4" strokeWidth={1.5} />
            ) : (
              <ChevronRight className="h-4 w-4" strokeWidth={1.5} />
            )}
            <span>{showRawText ? "收起解析后的简历原文" : "查看解析后的简历原文"}</span>
          </button>

          {!confirmDelete ? (
            <button
              type="button"
              onClick={() => setConfirmDelete(true)}
              className="inline-flex items-center gap-1 text-[12.5px] text-ink-muted hover:text-reject-ink"
            >
              <Trash2 className="h-3.5 w-3.5" strokeWidth={1.5} />
              <span>删除记录</span>
            </button>
          ) : (
            <div className="flex items-center gap-2">
              <span className="text-[12.5px] text-reject-ink">确认删除该候选人？</span>
              <button
                type="button"
                onClick={() => deleteMutation.mutate()}
                disabled={deleteMutation.isPending}
                className="hm-btn-danger py-1 px-2.5 text-[12px]"
              >
                {deleteMutation.isPending ? "删除中…" : "确认删除"}
              </button>
              <button
                type="button"
                onClick={() => setConfirmDelete(false)}
                className="hm-btn-ghost py-1 px-2 text-[12px]"
              >
                取消
              </button>
            </div>
          )}
        </div>

        {showRawText && (
          <div className="space-y-1.5">
            {candidate.parse_message && (
              <div className="text-[12px] text-ink-muted">解析说明：{candidate.parse_message}</div>
            )}
            <pre className="max-h-72 overflow-auto whitespace-pre-wrap rounded-md border border-line bg-paper-subtle p-3.5 font-mono text-[12px] leading-relaxed text-ink-secondary">
              {candidate.resume_text}
            </pre>
          </div>
        )}
      </footer>
    </article>
  );
}
