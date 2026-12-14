import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertCircle, ArrowUpRight, FileText, FileUp, Upload, X } from "lucide-react";
import { Link, useSearchParams } from "react-router-dom";
import { RiskBadge, RuleDecisionBadge } from "../components/StatusBadges";
import { api } from "../lib/api";

const SAMPLE_RESUME = `姓名：陈思远
教育背景
华东师范大学 软件工程 本科 2022.09-2026.06
实习经历
2025.06-2025.09 某AI科技公司 产品经理实习生，负责企业知识库问答的需求分析与PRD撰写，设计Prompt评估体系并推动RAG检索优化上线，问答准确率提升14%。
项目经历
2024.11-2025.02 智能简历初筛系统，主导原型设计（Figma）与规则指标体系搭建，使用SQL和Python分析筛选漏斗，复核耗时降低30%。
专业技能
SQL、Python、PRD、Figma、Axure、数据分析、大模型、Prompt、RAG、A/B测试
语言：英语 CET-6`;

export default function ImportPage() {
  const queryClient = useQueryClient();
  const [searchParams] = useSearchParams();
  const initialJob = searchParams.get("job") || "";

  const [jobId, setJobId] = useState(initialJob);
  const [mode, setMode] = useState("files");
  const [files, setFiles] = useState([]);
  const [dragging, setDragging] = useState(false);
  const [candidateName, setCandidateName] = useState("");
  const [resumeText, setResumeText] = useState("");
  const [enableAi, setEnableAi] = useState(false);
  const [aiProvider, setAiProvider] = useState("mock");
  const [results, setResults] = useState([]);
  const [errors, setErrors] = useState([]);

  const { data: jobsData } = useQuery({
    queryKey: ["jobs"],
    queryFn: api.listJobs,
  });
  const { data: health } = useQuery({
    queryKey: ["system", "health"],
    queryFn: api.health,
    staleTime: 60_000,
  });
  const { data: aiData } = useQuery({
    queryKey: ["ai", "settings"],
    queryFn: api.getAiSettings,
  });

  const jobs = jobsData?.items || [];

  useEffect(() => {
    if (!jobId && jobs.length > 0) {
      setJobId(String(jobs[0].id));
    }
  }, [jobs, jobId]);

  useEffect(() => {
    if (aiData?.settings) {
      setEnableAi(Boolean(aiData.settings.enabled));
      setAiProvider(aiData.settings.provider || "mock");
    }
  }, [aiData]);

  const filesMutation = useMutation({
    mutationFn: () => {
      const fd = new FormData();
      files.forEach((f) => fd.append("files", f));
      if (enableAi) {
        fd.append("enable_ai_review", "true");
        fd.append("ai_provider", aiProvider);
      }
      return api.screenFiles(jobId, fd);
    },
    onSuccess: (data) => {
      setResults(data.items || []);
      setErrors(data.errors || []);
      setFiles([]);
      queryClient.invalidateQueries({ queryKey: ["candidates"] });
      queryClient.invalidateQueries({ queryKey: ["jobs"] });
    },
  });

  const textMutation = useMutation({
    mutationFn: () =>
      api.screenText(jobId, {
        candidate_name: candidateName,
        resume_text: resumeText,
        ai: enableAi ? { enabled: true, provider: aiProvider } : { enabled: false },
      }),
    onSuccess: (data) => {
      setResults(data.candidate ? [data.candidate] : []);
      setErrors([]);
      setCandidateName("");
      setResumeText("");
      queryClient.invalidateQueries({ queryKey: ["candidates"] });
      queryClient.invalidateQueries({ queryKey: ["jobs"] });
    },
  });

  const addFiles = (fileList) => {
    const incoming = Array.from(fileList || []);
    setFiles((prev) => [...prev, ...incoming].slice(0, 20));
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!jobId) return;
    setResults([]);
    setErrors([]);
    if (mode === "files") {
      if (!files.length) return;
      filesMutation.mutate();
    } else {
      if (resumeText.trim().length < 5) return;
      textMutation.mutate();
    }
  };

  const isSubmitting = filesMutation.isPending || textMutation.isPending;
  const submitError = filesMutation.error || textMutation.error;
  const ocrInfo = health?.ocr;

  return (
    <div className="p-4 sm:p-6 max-w-[1040px] mx-auto space-y-5">
      <header className="space-y-1">
        <h1 className="text-[22px] sm:text-[24px] font-semibold tracking-[-0.02em] text-ink">
          简历导入与初筛
        </h1>
        <p className="text-[13px] text-ink-muted">
          支持单次最多 20 份简历批量上传（TXT / DOCX / PDF / PNG / JPG）或直接粘贴纯文本，即时产出规则评分与证据档案。
        </p>
      </header>

      {jobs.length === 0 ? (
        <div className="hm-sheet p-8 text-center space-y-3">
          <p className="text-[14.5px] font-medium text-ink">暂无可投递岗位</p>
          <p className="text-[13px] text-ink-muted">
            请先在“岗位与规则”中创建一个岗位 JD，系统才能按岗位规则评估简历。
          </p>
          <Link to="/jobs" className="hm-btn-primary">
            前往创建岗位
          </Link>
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="hm-sheet divide-y divide-line">
          {/* Job & Mode Selection */}
          <div className="p-5 flex flex-wrap items-end justify-between gap-4">
            <div className="space-y-1 min-w-[220px] flex-1 max-w-md">
              <label htmlFor="import-job" className="block text-[13px] font-medium text-ink">
                目标招聘岗位
              </label>
              <select
                id="import-job"
                value={jobId}
                onChange={(e) => setJobId(e.target.value)}
                className="hm-select w-full"
              >
                {jobs.map((job) => (
                  <option key={job.id} value={String(job.id)}>
                    {job.title}（{job.profile_name}）
                  </option>
                ))}
              </select>
            </div>

            <div className="inline-flex rounded-md border border-line bg-paper-subtle p-0.5 text-[13px]">
              <button
                type="button"
                onClick={() => setMode("files")}
                className={`rounded px-3 py-1.5 transition-colors ${
                  mode === "files"
                    ? "bg-paper text-ink font-medium"
                    : "text-ink-muted hover:text-ink"
                }`}
              >
                批量文件上传
              </button>
              <button
                type="button"
                onClick={() => setMode("text")}
                className={`rounded px-3 py-1.5 transition-colors ${
                  mode === "text"
                    ? "bg-paper text-ink font-medium"
                    : "text-ink-muted hover:text-ink"
                }`}
              >
                粘贴简历文本
              </button>
            </div>
          </div>

          {/* Input Body */}
          <div className="p-5 space-y-4">
            {mode === "files" ? (
              <>
                <div
                  onDragOver={(e) => {
                    e.preventDefault();
                    setDragging(true);
                  }}
                  onDragLeave={() => setDragging(false)}
                  onDrop={(e) => {
                    e.preventDefault();
                    setDragging(false);
                    addFiles(e.dataTransfer.files);
                  }}
                  className={`rounded-lg border border-dashed p-7 text-center transition-colors ${
                    dragging
                      ? "border-brand bg-brand-soft/60"
                      : "border-line-strong bg-paper-subtle/60 hover:border-brand/60"
                  }`}
                >
                  <Upload className="mx-auto h-6 w-6 text-brand" strokeWidth={1.5} />
                  <p className="mt-2 text-[14px] font-medium text-ink">
                    拖拽简历文件到此处，或点击选择本地文件
                  </p>
                  <p className="mt-1 text-[12.5px] text-ink-muted">
                    支持 TXT、DOCX、PDF、PNG、JPG（单文件 ≤ 10MB，单次最多 20 份）
                  </p>
                  <label className="mt-3 inline-flex cursor-pointer hm-btn-secondary">
                    <FileUp className="h-4 w-4" strokeWidth={1.5} />
                    <span>选择简历文件</span>
                    <input
                      type="file"
                      multiple
                      accept=".txt,.docx,.pdf,.png,.jpg,.jpeg"
                      onChange={(e) => {
                        addFiles(e.target.files);
                        e.target.value = "";
                      }}
                      className="sr-only"
                    />
                  </label>
                </div>

                {ocrInfo && (
                  <p className="text-[12.5px] text-ink-muted">
                    OCR 状态：
                    {ocrInfo.image_ocr_available
                      ? "图片与扫描版 PDF 自动 OCR 回退已就绪。"
                      : "当前环境未安装 Tesseract，TXT / DOCX / 文本型 PDF 可正常解析，图片与扫描版 PDF 需部署容器内 Tesseract 支持。"}
                  </p>
                )}

                {files.length > 0 && (
                  <ul className="divide-y divide-line border-y border-line">
                    {files.map((file, idx) => (
                      <li
                        key={`${file.name}-${idx}`}
                        className="flex items-center justify-between gap-3 py-2 text-[13px]"
                      >
                        <div className="flex items-center gap-2 min-w-0">
                          <FileText className="h-4 w-4 text-ink-muted shrink-0" strokeWidth={1.5} />
                          <span className="truncate font-mono text-[12.5px] text-ink">
                            {file.name}
                          </span>
                          <span className="text-[12px] text-ink-muted tabular shrink-0">
                            {(file.size / 1024).toFixed(1)} KB
                          </span>
                        </div>
                        <button
                          type="button"
                          onClick={() => setFiles((prev) => prev.filter((_, i) => i !== idx))}
                          className="rounded p-1 text-ink-muted hover:bg-rail hover:text-ink"
                          aria-label={`移除 ${file.name}`}
                        >
                          <X className="h-3.5 w-3.5" strokeWidth={1.5} />
                        </button>
                      </li>
                    ))}
                  </ul>
                )}
              </>
            ) : (
              <div className="space-y-3">
                <div className="flex flex-wrap items-end justify-between gap-2">
                  <div className="space-y-1 flex-1 min-w-[200px] max-w-xs">
                    <label htmlFor="cand-name" className="block text-[13px] font-medium text-ink">
                      候选人姓名（选填）
                    </label>
                    <input
                      id="cand-name"
                      type="text"
                      value={candidateName}
                      onChange={(e) => setCandidateName(e.target.value)}
                      placeholder="留空时自动从简历首行提取"
                      className="hm-input"
                    />
                  </div>
                  <button
                    type="button"
                    onClick={() => {
                      setCandidateName("陈思远");
                      setResumeText(SAMPLE_RESUME);
                    }}
                    className="hm-btn-ghost text-[12.5px]"
                  >
                    填入示例简历
                  </button>
                </div>

                <div className="space-y-1">
                  <label htmlFor="resume-text" className="block text-[13px] font-medium text-ink">
                    简历正文
                  </label>
                  <textarea
                    id="resume-text"
                    rows={11}
                    value={resumeText}
                    onChange={(e) => setResumeText(e.target.value)}
                    placeholder="粘贴候选人完整简历内容（教育背景、实习/项目经历、技能等）…"
                    className="hm-input leading-relaxed"
                  />
                </div>
              </div>
            )}

            {/* Optional AI Review Toggle */}
            <div className="flex flex-wrap items-center justify-between gap-3 pt-3 border-t border-line">
              <div className="flex flex-wrap items-center gap-3">
                <label className="inline-flex items-center gap-2 text-[13px] text-ink cursor-pointer">
                  <input
                    type="checkbox"
                    checked={enableAi}
                    onChange={(e) => setEnableAi(e.target.checked)}
                    className="h-4 w-4 accent-brand rounded"
                  />
                  <span>同步执行 AI 证据复核（不修改规则分）</span>
                </label>
                {enableAi && (
                  <select
                    aria-label="AI 复核引擎"
                    value={aiProvider}
                    onChange={(e) => setAiProvider(e.target.value)}
                    className="hm-select py-1 text-[12.5px]"
                  >
                    <option value="mock">Mock 规则核验</option>
                    <option value="deepseek">DeepSeek</option>
                    <option value="openai">OpenAI</option>
                    <option value="openai_compatible">自定义 OpenAI 兼容</option>
                  </select>
                )}
              </div>

              <button
                type="submit"
                disabled={
                  isSubmitting ||
                  (mode === "files" ? files.length === 0 : resumeText.trim().length < 5)
                }
                className="hm-btn-primary"
              >
                {isSubmitting ? "正在解析与评分…" : "开始规则初筛"}
              </button>
            </div>

            {submitError && (
              <div
                role="alert"
                className="rounded-md border border-reject-border bg-reject-bg px-3 py-2 text-[13px] text-reject-ink"
              >
                {submitError.message}
              </div>
            )}
          </div>
        </form>
      )}

      {/* Results Table */}
      {(results.length > 0 || errors.length > 0) && (
        <section className="hm-sheet divide-y divide-line">
          <div className="px-5 py-3.5 flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-[15.5px] font-semibold text-ink">
              本次初筛结果（成功 {results.length} 份{errors.length ? `，失败 ${errors.length} 份` : ""}）
            </h2>
            <Link to={`/?job=${jobId}`} className="text-[13px] font-medium text-brand hover:underline">
              前往工作台查看全部
            </Link>
          </div>

          {results.length > 0 && (
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-[13px]">
                <thead>
                  <tr className="border-b border-line bg-paper-subtle text-ink-muted">
                    <th className="py-2.5 px-4 font-medium">候选人</th>
                    <th className="py-2.5 px-4 font-medium">综合分</th>
                    <th className="py-2.5 px-4 font-medium">规则结论</th>
                    <th className="py-2.5 px-4 font-medium">风险</th>
                    <th className="py-2.5 px-4 font-medium">解析方式</th>
                    <th className="py-2.5 px-4 font-medium text-right">操作</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {results.map((item) => (
                    <tr key={item.id} className="hover:bg-paper-subtle/60">
                      <td className="py-2.5 px-4 font-medium text-ink">
                        <div>{item.candidate_name}</div>
                        {item.source_filename && (
                          <div className="font-mono text-[11.5px] text-ink-muted">
                            {item.source_filename}
                          </div>
                        )}
                      </td>
                      <td className="py-2.5 px-4 font-semibold tabular text-ink">
                        {item.scores?.overall ?? 0}/5
                      </td>
                      <td className="py-2.5 px-4">
                        <RuleDecisionBadge decision={item.rule_decision} />
                      </td>
                      <td className="py-2.5 px-4">
                        <RiskBadge level={item.risk_level} />
                      </td>
                      <td className="py-2.5 px-4 text-ink-secondary">
                        {item.parse_method === "ocr" ? "OCR" : "文本"} /{" "}
                        {item.parse_quality === "ok" ? "清晰" : "偏弱"}
                      </td>
                      <td className="py-2.5 px-4 text-right">
                        <Link
                          to={`/?job=${item.job_id}&candidate=${item.id}`}
                          className="inline-flex items-center gap-1 font-medium text-brand hover:underline"
                        >
                          <span>打开档案</span>
                          <ArrowUpRight className="h-3.5 w-3.5" strokeWidth={1.5} />
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {errors.length > 0 && (
            <div className="p-4 space-y-1.5 bg-reject-bg/40">
              {errors.map((err, idx) => (
                <div key={idx} className="flex items-center gap-2 text-[13px] text-reject-ink">
                  <AlertCircle className="h-4 w-4 shrink-0" strokeWidth={1.5} />
                  <span className="font-mono">{err.filename}</span>
                  <span>：{err.error}</span>
                </div>
              ))}
            </div>
          )}
        </section>
      )}
    </div>
  );
}
