import { useEffect, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Download, FileUp, Search, SlidersHorizontal } from "lucide-react";
import { Link, useSearchParams } from "react-router-dom";
import CandidateDossier from "../components/CandidateDossier";
import {
  HumanDecisionBadge,
  RuleDecisionBadge,
  ScoreTicks,
} from "../components/StatusBadges";
import { api } from "../lib/api";

const FUNNEL_TABS = [
  { key: "all", label: "全部" },
  { key: "pass", label: "推荐进入下一轮", shortLabel: "推荐" },
  { key: "review", label: "建议人工复核", shortLabel: "复核" },
  { key: "reject", label: "暂不推荐", shortLabel: "暂不推荐" },
  { key: "pending_human", label: "待人工终审", shortLabel: "待终审" },
];

const RISK_INLINE = {
  low: { label: "低风险", className: "text-pass-ink" },
  medium: { label: "中风险", className: "text-review-ink" },
  high: { label: "高风险", className: "text-reject-ink" },
};

export default function WorkbenchPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const jobIdParam = searchParams.get("job") || "";
  const candParam = searchParams.get("candidate") ? Number(searchParams.get("candidate")) : null;

  const [funnelTab, setFunnelTab] = useState("all");
  const [searchText, setSearchText] = useState("");
  const [sortBy, setSortBy] = useState("score_desc");
  const [selectedId, setSelectedId] = useState(candParam);
  const [mobilePane, setMobilePane] = useState(candParam ? "dossier" : "queue");

  const { data: jobsData, isLoading: jobsLoading } = useQuery({
    queryKey: ["jobs"],
    queryFn: api.listJobs,
  });
  const jobs = jobsData?.items || [];

  const queryFilter = useMemo(() => {
    const params = {
      job_id: jobIdParam || undefined,
      q: searchText.trim() || undefined,
      sort: sortBy,
    };
    if (funnelTab === "pass") params.rule_decision = "推荐进入下一轮";
    if (funnelTab === "review") params.rule_decision = "建议人工复核";
    if (funnelTab === "reject") params.rule_decision = "暂不推荐";
    if (funnelTab === "pending_human") params.human_decision = "pending";
    return params;
  }, [jobIdParam, funnelTab, searchText, sortBy]);

  const {
    data: listData,
    isLoading: listLoading,
    isError: listError,
    error: listErrObj,
  } = useQuery({
    queryKey: ["candidates", queryFilter],
    queryFn: () => api.listCandidates(queryFilter),
  });

  const candidates = listData?.items || [];
  const summary = listData?.summary || {
    total: 0,
    pass_count: 0,
    review_count: 0,
    reject_count: 0,
    pending_human: 0,
    advanced: 0,
    high_risk: 0,
  };

  useEffect(() => {
    if (candParam && candParam !== selectedId) {
      setSelectedId(candParam);
    }
  }, [candParam]);

  useEffect(() => {
    if (!candidates.length) {
      setSelectedId(null);
      return;
    }
    const exists = candidates.some((c) => c.id === selectedId);
    if (!exists) {
      setSelectedId(candidates[0].id);
    }
  }, [candidates, selectedId]);

  const { data: detailData, isLoading: detailLoading } = useQuery({
    queryKey: ["candidate", selectedId],
    queryFn: () => api.getCandidate(selectedId),
    enabled: Boolean(selectedId),
  });

  const handleJobChange = (nextJobId) => {
    const next = new URLSearchParams(searchParams);
    if (nextJobId) next.set("job", nextJobId);
    else next.delete("job");
    next.delete("candidate");
    setSearchParams(next);
  };

  const handleSelectCandidate = (id) => {
    setSelectedId(id);
    setMobilePane("dossier");
    const next = new URLSearchParams(searchParams);
    next.set("candidate", String(id));
    setSearchParams(next, { replace: true });
  };

  const handleQueueKeyDown = (e) => {
    if (!candidates.length) return;
    if (e.key !== "ArrowDown" && e.key !== "ArrowUp") return;
    e.preventDefault();
    const idx = candidates.findIndex((c) => c.id === selectedId);
    const nextIdx =
      e.key === "ArrowDown"
        ? Math.min(candidates.length - 1, idx + 1)
        : Math.max(0, idx - 1);
    if (candidates[nextIdx]) {
      handleSelectCandidate(candidates[nextIdx].id);
    }
  };

  const tabCount = (key) => {
    if (key === "all") return summary.total;
    if (key === "pass") return summary.pass_count;
    if (key === "review") return summary.review_count;
    if (key === "reject") return summary.reject_count;
    if (key === "pending_human") return summary.pending_human;
    return 0;
  };

  const importHref = jobIdParam ? `/import?job=${jobIdParam}` : "/import";

  return (
    <div className="p-3.5 sm:p-6 max-w-[1440px] mx-auto space-y-3.5 sm:space-y-4">
      {/* Top Action Header */}
      <header className="flex flex-wrap items-center justify-between gap-2.5 sm:gap-3">
        <div className="flex flex-wrap items-center gap-2.5 sm:gap-3 min-w-0">
          <h1 className="text-[22px] sm:text-[24px] font-semibold tracking-[-0.02em] text-ink leading-tight">
            初筛工作台
          </h1>
          <select
            aria-label="按岗位筛选"
            value={jobIdParam}
            onChange={(e) => handleJobChange(e.target.value)}
            disabled={jobsLoading}
            className="hm-select min-w-[168px] sm:min-w-[208px] py-1.5"
          >
            <option value="">全部岗位（{jobs.length} 个）</option>
            {jobs.map((job) => (
              <option key={job.id} value={String(job.id)}>
                {job.title}（{job.stats?.total ?? 0} 人）
              </option>
            ))}
          </select>
        </div>

        <div className="flex items-center gap-2">
          {jobIdParam ? (
            <a href={api.exportJobCsvUrl(jobIdParam)} download className="hm-btn-secondary py-1.5">
              <Download className="h-4 w-4" strokeWidth={1.5} />
              <span>导出 CSV</span>
            </a>
          ) : (
            <button
              type="button"
              disabled
              title="请先在左侧选择具体岗位后再导出 CSV"
              className="hm-btn-secondary py-1.5"
            >
              <Download className="h-4 w-4" strokeWidth={1.5} />
              <span>导出 CSV</span>
            </button>
          )}
          <Link to={importHref} className="hm-btn-primary py-1.5">
            <FileUp className="h-4 w-4" strokeWidth={1.5} />
            <span>导入简历</span>
          </Link>
        </div>
      </header>

      {/* Funnel Filter Strip + Search */}
      <div className="flex flex-col gap-2.5 lg:flex-row lg:items-center lg:justify-between border-b border-line pb-3">
        <div
          className="flex items-center gap-1 overflow-x-auto pb-0.5 lg:pb-0"
          role="tablist"
          aria-label="初筛漏斗筛选"
        >
          {FUNNEL_TABS.map((tab) => {
            const active = funnelTab === tab.key;
            return (
              <button
                key={tab.key}
                type="button"
                role="tab"
                aria-selected={active}
                onClick={() => setFunnelTab(tab.key)}
                className={`inline-flex shrink-0 items-center gap-1.5 rounded-md border px-2.5 py-1.5 text-[12.5px] sm:text-[13px] transition-colors ${
                  active
                    ? "border-brand-border bg-brand-soft text-brand font-medium"
                    : "border-transparent bg-transparent text-ink-secondary hover:bg-rail hover:text-ink"
                }`}
              >
                <span className="sm:hidden">{tab.shortLabel || tab.label}</span>
                <span className="hidden sm:inline">{tab.label}</span>
                <span className="tabular text-[12px] opacity-80">{tabCount(tab.key)}</span>
              </button>
            );
          })}
        </div>

        <div className="flex items-center gap-2 w-full lg:w-auto">
          <div className="relative flex-1 lg:w-[232px]">
            <Search
              className="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-ink-muted"
              strokeWidth={1.5}
            />
            <input
              type="search"
              value={searchText}
              onChange={(e) => setSearchText(e.target.value)}
              placeholder="搜索姓名或关键词"
              aria-label="搜索候选人姓名、文件名或关键词"
              className="hm-input pl-8 py-1.5 text-[13px]"
            />
          </div>
          <select
            aria-label="排序方式"
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value)}
            className="hm-select shrink-0 py-1.5 text-[12.5px] sm:text-[13px]"
          >
            <option value="score_desc">按综合分</option>
            <option value="newest">按最新导入</option>
          </select>
        </div>
      </div>

      {/* Master-Detail Split */}
      {listError ? (
        <div className="hm-sheet p-6 text-reject-ink text-[13.5px]">
          加载候选人列表失败：{listErrObj.message}
        </div>
      ) : (
        <div className="space-y-3">
          {/* Mobile Pane Switcher */}
          <div className="lg:hidden grid grid-cols-2 gap-1 rounded-md border border-line bg-paper p-1 text-[13px]">
            <button
              type="button"
              onClick={() => setMobilePane("queue")}
              className={`rounded py-1.5 font-medium transition-colors tabular ${
                mobilePane === "queue"
                  ? "bg-brand-soft text-brand"
                  : "text-ink-secondary hover:text-ink"
              }`}
            >
              候选人队列（{candidates.length}）
            </button>
            <button
              type="button"
              onClick={() => setMobilePane("dossier")}
              disabled={!selectedId}
              className={`rounded py-1.5 font-medium truncate px-2 transition-colors disabled:opacity-40 ${
                mobilePane === "dossier"
                  ? "bg-brand-soft text-brand"
                  : "text-ink-secondary hover:text-ink"
              }`}
            >
              评估档案{detailData?.candidate?.candidate_name ? ` · ${detailData.candidate.candidate_name}` : ""}
            </button>
          </div>

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-[348px_minmax(0,1fr)] items-start">
            {/* Left Candidate Queue */}
            <section
              aria-label="候选人队列"
              onKeyDown={handleQueueKeyDown}
              className={`hm-sheet overflow-hidden lg:sticky lg:top-4 lg:max-h-[calc(100vh-148px)] flex-col ${
                mobilePane === "queue" ? "flex" : "hidden lg:flex"
              }`}
            >
              <div className="flex items-center justify-between border-b border-line bg-paper-subtle px-3.5 py-2.5 text-[12.5px] text-ink-muted">
                <span className="tabular">当前显示 {candidates.length} 位候选人</span>
                <span className="tabular">已推进 {summary.advanced} 人</span>
              </div>

              {listLoading ? (
                <div className="divide-y divide-line p-3 space-y-3">
                  {[1, 2, 3, 4].map((i) => (
                    <div key={i} className="h-16 animate-pulse rounded bg-paper-subtle" />
                  ))}
                </div>
              ) : candidates.length === 0 ? (
                <div className="p-6 text-center space-y-3">
                  <p className="text-[13.5px] font-medium text-ink">当前筛选条件下暂无候选人</p>
                  <p className="text-[12.5px] text-ink-muted leading-relaxed">
                    {jobs.length === 0
                      ? "先在“岗位与规则”中创建一个岗位 JD，再批量上传或粘贴简历。"
                      : "可以切换漏斗标签、清空搜索词，或直接导入新简历。"}
                  </p>
                  <div className="flex items-center justify-center gap-2 pt-1">
                    {funnelTab !== "all" || searchText ? (
                      <button
                        type="button"
                        onClick={() => {
                          setFunnelTab("all");
                          setSearchText("");
                        }}
                        className="hm-btn-secondary py-1.5 text-[12.5px]"
                      >
                        重置筛选
                      </button>
                    ) : null}
                    {jobs.length === 0 ? (
                      <Link to="/jobs" className="hm-btn-primary py-1.5 text-[12.5px]">
                        <SlidersHorizontal className="h-3.5 w-3.5" strokeWidth={1.5} />
                        <span>创建第一个岗位</span>
                      </Link>
                    ) : (
                      <Link to={importHref} className="hm-btn-primary py-1.5 text-[12.5px]">
                        <FileUp className="h-3.5 w-3.5" strokeWidth={1.5} />
                        <span>导入简历</span>
                      </Link>
                    )}
                  </div>
                </div>
              ) : (
                <ul className="divide-y divide-line overflow-y-auto" role="listbox">
                  {candidates.map((item) => {
                    const active = item.id === selectedId;
                    const riskText = RISK_INLINE[item.risk_level] || {
                      label: item.risk_level,
                      className: "text-ink-muted",
                    };
                    return (
                      <li key={item.id} role="option" aria-selected={active}>
                        <button
                          type="button"
                          onClick={() => handleSelectCandidate(item.id)}
                          className={`w-full text-left px-3.5 py-3 transition-colors duration-150 ${
                            active ? "bg-brand-soft/75" : "bg-paper hover:bg-paper-subtle"
                          }`}
                        >
                          <div className="flex items-start justify-between gap-2">
                            <div className="min-w-0">
                              <div className="flex items-center gap-2">
                                <span
                                  className={`truncate text-[14.5px] font-semibold ${
                                    active ? "text-brand" : "text-ink"
                                  }`}
                                >
                                  {item.candidate_name}
                                </span>
                                <HumanDecisionBadge decision={item.human_decision} />
                              </div>
                              <div className="truncate text-[12px] text-ink-muted mt-0.5">
                                {item.job_title}
                              </div>
                            </div>
                            <div className="text-right shrink-0">
                              <div className="text-[14.5px] font-semibold text-ink tabular">
                                {item.scores?.overall ?? 0}/5
                              </div>
                              <div className="mt-1">
                                <ScoreTicks score={item.scores?.overall} size="sm" />
                              </div>
                            </div>
                          </div>

                          <div className="mt-2 flex flex-wrap items-center gap-2">
                            <RuleDecisionBadge decision={item.rule_decision} compact />
                            <span className={`text-[12px] font-medium ${riskText.className}`}>
                              {riskText.label}
                            </span>
                            <span className="ml-auto text-[11.5px] text-ink-muted tabular">
                              经{item.scores?.experience} · 技{item.scores?.skills} · 教{item.scores?.education}
                            </span>
                          </div>
                        </button>
                      </li>
                    );
                  })}
                </ul>
              )}
            </section>

            {/* Right Candidate Dossier */}
            <section
              aria-label="候选人评估详情"
              className={`min-w-0 ${mobilePane === "dossier" ? "block" : "hidden lg:block"}`}
            >
              {!selectedId ? (
                <div className="hm-sheet p-10 text-center space-y-2">
                  <p className="text-[14.5px] font-medium text-ink">选择左侧候选人查看完整评估档案</p>
                  <p className="text-[13px] text-ink-muted">
                    包含五维规则打分、原文证据摘录、风险核验、可选 AI 复核与面试追问清单。
                  </p>
                </div>
              ) : detailLoading || !detailData?.candidate ? (
                <div className="hm-sheet p-6 space-y-4">
                  <div className="h-8 w-56 animate-pulse rounded bg-paper-subtle" />
                  <div className="h-24 animate-pulse rounded bg-paper-subtle" />
                  <div className="h-52 animate-pulse rounded bg-paper-subtle" />
                </div>
              ) : (
                <CandidateDossier
                  candidate={detailData.candidate}
                  onDeleted={() => {
                    setSelectedId(null);
                    setMobilePane("queue");
                  }}
                />
              )}
            </section>
          </div>
        </div>
      )}
    </div>
  );
}
