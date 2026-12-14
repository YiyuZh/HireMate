import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, FileUp, Plus, Trash2 } from "lucide-react";
import { Link } from "react-router-dom";
import { api } from "../lib/api";
import { BASE_DIMENSION_KEYS, DIMENSIONS } from "../lib/constants";

const EMPTY_FORM = {
  title: "",
  department: "",
  raw_jd: "",
  profile: "",
  weights: { education: 0.25, experience: 0.25, skills: 0.25, expression: 0.25 },
  thresholds: { pass_line: 4, review_line: 3, min_experience: 2, min_skill: 2, min_expression: 2 },
  hard_gates: {},
  rescore_candidates: true,
};

const DIM_LABEL_MAP = Object.fromEntries(DIMENSIONS.map((d) => [d.key, d.label]));

export default function JobsPage() {
  const queryClient = useQueryClient();
  const [selectedJobId, setSelectedJobId] = useState(null);
  const [creatingNew, setCreatingNew] = useState(false);
  const [form, setForm] = useState(EMPTY_FORM);
  const [notice, setNotice] = useState("");
  const [confirmDelete, setConfirmDelete] = useState(false);

  const { data: jobsData, isLoading: jobsLoading } = useQuery({
    queryKey: ["jobs"],
    queryFn: api.listJobs,
  });
  const { data: profilesData } = useQuery({
    queryKey: ["system", "profiles"],
    queryFn: api.profiles,
    staleTime: 300_000,
  });

  const jobs = jobsData?.items || [];
  const profiles = profilesData?.profiles || [];
  const hardGateLabels = profilesData?.hard_gates || {};

  useEffect(() => {
    if (creatingNew) return;
    if (!jobs.length) {
      setSelectedJobId(null);
      return;
    }
    if (!selectedJobId || !jobs.some((j) => j.id === selectedJobId)) {
      setSelectedJobId(jobs[0].id);
    }
  }, [jobs, selectedJobId, creatingNew]);

  const activeJob = creatingNew ? null : jobs.find((j) => j.id === selectedJobId) || null;

  useEffect(() => {
    setConfirmDelete(false);
    setNotice("");
    if (creatingNew) {
      setForm(EMPTY_FORM);
      return;
    }
    if (!activeJob) return;
    const cfg = activeJob.resolved_scoring_config || {};
    setForm({
      title: activeJob.title || "",
      department: activeJob.department || "",
      raw_jd: activeJob.raw_jd || "",
      profile: activeJob.scoring_overrides?.profile || "",
      weights: { ...EMPTY_FORM.weights, ...(cfg.weights || {}) },
      thresholds: { ...EMPTY_FORM.thresholds, ...(cfg.thresholds || {}) },
      hard_gates: { ...(cfg.hard_gates || {}) },
      rescore_candidates: true,
    });
  }, [activeJob?.id, creatingNew]);

  const handleApplyProfilePreset = (profileKey) => {
    const preset = profiles.find((p) => p.key === profileKey);
    if (!preset) {
      setForm((prev) => ({ ...prev, profile: "" }));
      return;
    }
    setForm((prev) => ({
      ...prev,
      profile: profileKey,
      weights: { ...preset.weights },
      thresholds: { ...preset.thresholds },
      hard_gates: { ...preset.hard_gates },
    }));
  };

  const weightSum = BASE_DIMENSION_KEYS.reduce(
    (acc, key) => acc + (Number(form.weights[key]) || 0),
    0
  );
  const weightSumOk = Math.abs(weightSum - 1) <= 0.015;

  const saveMutation = useMutation({
    mutationFn: () => {
      const overrides = {
        profile: form.profile || undefined,
        weights: Object.fromEntries(
          BASE_DIMENSION_KEYS.map((k) => [k, Number(form.weights[k]) || 0])
        ),
        thresholds: Object.fromEntries(
          Object.entries(form.thresholds).map(([k, v]) => [k, Number(v) || 1])
        ),
        hard_gates: form.hard_gates,
      };
      if (creatingNew || !activeJob) {
        return api.createJob({
          title: form.title,
          department: form.department,
          raw_jd: form.raw_jd,
          scoring_overrides: overrides,
        });
      }
      return api.updateJob(activeJob.id, {
        title: form.title,
        department: form.department,
        raw_jd: form.raw_jd,
        scoring_overrides: overrides,
        rescore_candidates: form.rescore_candidates,
      });
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ["jobs"] });
      queryClient.invalidateQueries({ queryKey: ["candidates"] });
      const saved = data.job;
      setCreatingNew(false);
      setSelectedJobId(saved.id);
      setNotice(
        creatingNew
          ? "岗位已创建，现在可以直接导入候选人简历。"
          : form.rescore_candidates
            ? "岗位规则已保存，并已按新规则重算全部候选人。"
            : "岗位规则已保存。"
      );
      setTimeout(() => setNotice(""), 3200);
    },
  });

  const deleteMutation = useMutation({
    mutationFn: () => api.deleteJob(activeJob.id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["jobs"] });
      queryClient.invalidateQueries({ queryKey: ["candidates"] });
      setSelectedJobId(null);
      setConfirmDelete(false);
    },
  });

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!weightSumOk) return;
    saveMutation.mutate();
  };

  return (
    <div className="p-4 sm:p-6 max-w-[1360px] mx-auto space-y-4">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-[22px] sm:text-[24px] font-semibold tracking-[-0.02em] text-ink">
            岗位与评分规则
          </h1>
          <p className="text-[13px] text-ink-muted mt-0.5">
            管理 JD 文本、角色模板、四维权重、最低门槛与硬门槛，支持保存后自动重算已有候选人。
          </p>
        </div>
        <button
          type="button"
          onClick={() => {
            setCreatingNew(true);
            setNotice("");
          }}
          className="hm-btn-primary"
        >
          <Plus className="h-4 w-4" strokeWidth={1.5} />
          <span>新建岗位</span>
        </button>
      </header>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-[312px_minmax(0,1fr)] items-start">
        {/* Left Job List */}
        <section className="hm-sheet overflow-hidden" aria-label="岗位列表">
          <div className="border-b border-line bg-paper-subtle px-3.5 py-2.5 text-[12.5px] text-ink-muted tabular">
            共 {jobs.length} 个岗位
          </div>
          {jobsLoading ? (
            <div className="p-3 space-y-2.5">
              {[1, 2, 3].map((i) => (
                <div key={i} className="h-16 animate-pulse rounded bg-paper-subtle" />
              ))}
            </div>
          ) : jobs.length === 0 ? (
            <div className="p-5 text-center text-[13px] text-ink-muted">
              还没有岗位，点击右上角“新建岗位”开始。
            </div>
          ) : (
            <ul className="divide-y divide-line">
              {jobs.map((job) => {
                const active = !creatingNew && job.id === selectedJobId;
                return (
                  <li key={job.id}>
                    <button
                      type="button"
                      onClick={() => {
                        setCreatingNew(false);
                        setSelectedJobId(job.id);
                      }}
                      className={`w-full text-left px-3.5 py-3 transition-colors ${
                        active ? "bg-brand-soft/75" : "bg-paper hover:bg-paper-subtle"
                      }`}
                    >
                      <div className="flex items-baseline justify-between gap-2">
                        <span
                          className={`truncate text-[14.5px] font-semibold ${
                            active ? "text-brand" : "text-ink"
                          }`}
                        >
                          {job.title}
                        </span>
                        <span className="shrink-0 text-[12px] text-ink-muted tabular">
                          {job.stats?.total ?? 0} 人
                        </span>
                      </div>
                      <div className="mt-0.5 text-[12px] text-ink-muted truncate">
                        {job.department ? `${job.department} · ` : ""}
                        {job.profile_name}
                      </div>
                      <div className="mt-1.5 flex items-center gap-2 text-[11.5px] tabular">
                        <span className="text-pass-ink">推荐 {job.stats?.pass_count ?? 0}</span>
                        <span className="text-review-ink">复核 {job.stats?.review_count ?? 0}</span>
                        <span className="text-reject-ink">淘汰 {job.stats?.reject_count ?? 0}</span>
                      </div>
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
        </section>

        {/* Right Job Editor Sheet */}
        <section className="hm-sheet">
          {!creatingNew && !activeJob ? (
            <div className="p-10 text-center space-y-3">
              <p className="text-[14.5px] font-medium text-ink">选择一个岗位或新建岗位</p>
              <button
                type="button"
                onClick={() => setCreatingNew(true)}
                className="hm-btn-primary"
              >
                <Plus className="h-4 w-4" strokeWidth={1.5} />
                <span>新建岗位</span>
              </button>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="divide-y divide-line">
              <div className="p-5 flex flex-wrap items-center justify-between gap-3">
                <h2 className="text-[17px] font-semibold text-ink">
                  {creatingNew ? "新建岗位与规则" : `编辑岗位：${activeJob.title}`}
                </h2>
                {!creatingNew && activeJob && (
                  <Link
                    to={`/import?job=${activeJob.id}`}
                    className="hm-btn-secondary py-1.5 text-[12.5px]"
                  >
                    <FileUp className="h-3.5 w-3.5" strokeWidth={1.5} />
                    <span>为该岗位导入简历</span>
                  </Link>
                )}
              </div>

              {/* Basic JD Info */}
              <div className="p-5 space-y-4">
                <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                  <div className="space-y-1">
                    <label htmlFor="job-title" className="block text-[13px] font-medium text-ink">
                      岗位名称
                    </label>
                    <input
                      id="job-title"
                      type="text"
                      required
                      value={form.title}
                      onChange={(e) => setForm((p) => ({ ...p, title: e.target.value }))}
                      placeholder="例如：AI 产品经理实习生"
                      className="hm-input"
                    />
                  </div>
                  <div className="space-y-1">
                    <label htmlFor="job-dept" className="block text-[13px] font-medium text-ink">
                      所属部门（选填）
                    </label>
                    <input
                      id="job-dept"
                      type="text"
                      value={form.department}
                      onChange={(e) => setForm((p) => ({ ...p, department: e.target.value }))}
                      placeholder="例如：AI 应用产品部"
                      className="hm-input"
                    />
                  </div>
                </div>

                <div className="space-y-1">
                  <label htmlFor="job-jd" className="block text-[13px] font-medium text-ink">
                    岗位描述（JD 原文）
                  </label>
                  <textarea
                    id="job-jd"
                    required
                    rows={8}
                    value={form.raw_jd}
                    onChange={(e) => setForm((p) => ({ ...p, raw_jd: e.target.value }))}
                    placeholder="粘贴完整 JD，包含学历要求、岗位职责、任职要求与加分项，系统会自动解析技能与岗位模板。"
                    className="hm-input font-normal leading-relaxed"
                  />
                </div>
              </div>

              {/* Parsed JD Summary (flat hairline band, no nested box) */}
              {!creatingNew && activeJob?.parsed_jd && (
                <div className="px-5 py-3.5 bg-paper-subtle/70 space-y-2 text-[12.5px]">
                  <div className="font-medium text-ink-secondary">JD 自动解析预览</div>
                  <div className="flex flex-wrap gap-x-5 gap-y-1 text-ink-secondary">
                    <span>学历：{activeJob.parsed_jd.degree_requirement || "未明确"}</span>
                    <span>专业偏好：{activeJob.parsed_jd.major_preference || "未明确"}</span>
                    <span>实习要求：{activeJob.parsed_jd.internship_requirement || "未明确"}</span>
                  </div>
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="text-ink-muted">必备技能：</span>
                    {(activeJob.parsed_jd.required_skills || []).length ? (
                      activeJob.parsed_jd.required_skills.map((s) => (
                        <span
                          key={s}
                          className="rounded border border-brand-border bg-brand-soft px-1.5 py-0.5 text-brand"
                        >
                          {s}
                        </span>
                      ))
                    ) : (
                      <span className="text-ink-muted">无显式命中</span>
                    )}
                  </div>
                </div>
              )}

              {/* Scoring Template, Weights, Thresholds, Hard Gates */}
              <div className="p-5 space-y-5">
                <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 items-end">
                  <div className="space-y-1">
                    <label htmlFor="job-profile" className="block text-[13px] font-medium text-ink">
                      岗位评分模板
                    </label>
                    <select
                      id="job-profile"
                      value={form.profile}
                      onChange={(e) => handleApplyProfilePreset(e.target.value)}
                      className="hm-select w-full"
                    >
                      <option value="">根据 JD 自动识别</option>
                      {profiles.map((p) => (
                        <option key={p.key} value={p.key}>
                          {p.name}
                        </option>
                      ))}
                    </select>
                  </div>
                  <p className="text-[12.5px] text-ink-muted">
                    切换模板会同步载入该岗位推荐的默认权重与硬门槛，下方仍可逐项微调。
                  </p>
                </div>

                {/* Four Base Dimension Weights */}
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-[13.5px] font-medium text-ink">四维基础权重</span>
                    <span
                      className={`text-[12.5px] tabular font-medium ${
                        weightSumOk ? "text-pass-ink" : "text-reject-ink"
                      }`}
                    >
                      当前合计：{Math.round(weightSum * 100)}%
                      {!weightSumOk && "（请调整至 100%）"}
                    </span>
                  </div>
                  <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                    {BASE_DIMENSION_KEYS.map((key) => (
                      <div key={key} className="space-y-1">
                        <label
                          htmlFor={`w-${key}`}
                          className="block text-[12px] text-ink-secondary"
                        >
                          {DIM_LABEL_MAP[key]}
                        </label>
                        <input
                          id={`w-${key}`}
                          type="number"
                          step="0.02"
                          min="0"
                          max="1"
                          value={form.weights[key]}
                          onChange={(e) =>
                            setForm((p) => ({
                              ...p,
                              weights: { ...p.weights, [key]: e.target.value },
                            }))
                          }
                          className="hm-input tabular py-1.5 text-[13px]"
                        />
                      </div>
                    ))}
                  </div>
                </div>

                {/* Thresholds */}
                <div className="space-y-2">
                  <span className="block text-[13.5px] font-medium text-ink">
                    初筛分数门槛（1–5 分）
                  </span>
                  <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
                    {[
                      ["pass_line", "推荐推进线"],
                      ["review_line", "人工复核线"],
                      ["min_experience", "最低经历分"],
                      ["min_skill", "最低技能分"],
                      ["min_expression", "最低表达分"],
                    ].map(([key, label]) => (
                      <div key={key} className="space-y-1">
                        <label htmlFor={`th-${key}`} className="block text-[12px] text-ink-secondary">
                          {label}
                        </label>
                        <select
                          id={`th-${key}`}
                          value={form.thresholds[key]}
                          onChange={(e) =>
                            setForm((p) => ({
                              ...p,
                              thresholds: { ...p.thresholds, [key]: Number(e.target.value) },
                            }))
                          }
                          className="hm-select w-full tabular py-1.5 text-[13px]"
                        >
                          {[1, 2, 3, 4, 5].map((n) => (
                            <option key={n} value={n}>
                              ≥ {n} 分
                            </option>
                          ))}
                        </select>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Hard Gates (flat hairline checklist, zero nested cards) */}
                <div className="space-y-2">
                  <span className="block text-[13.5px] font-medium text-ink">
                    岗位硬门槛（触发时综合推荐度上限压至 3 分）
                  </span>
                  <div className="divide-y divide-line border-y border-line">
                    {Object.entries(hardGateLabels).map(([gateKey, label]) => (
                      <label
                        key={gateKey}
                        className="flex items-center gap-2.5 py-2.5 text-[13px] text-ink-secondary hover:text-ink cursor-pointer"
                      >
                        <input
                          type="checkbox"
                          checked={Boolean(form.hard_gates[gateKey])}
                          onChange={(e) =>
                            setForm((p) => ({
                              ...p,
                              hard_gates: { ...p.hard_gates, [gateKey]: e.target.checked },
                            }))
                          }
                          className="h-4 w-4 accent-brand rounded"
                        />
                        <span>{label}</span>
                      </label>
                    ))}
                  </div>
                </div>
              </div>

              {/* Save & Delete Footer */}
              <div className="p-5 flex flex-wrap items-center justify-between gap-3">
                <div className="flex flex-wrap items-center gap-3">
                  {!creatingNew && (
                    <label className="inline-flex items-center gap-2 text-[13px] text-ink-secondary cursor-pointer">
                      <input
                        type="checkbox"
                        checked={form.rescore_candidates}
                        onChange={(e) =>
                          setForm((p) => ({ ...p, rescore_candidates: e.target.checked }))
                        }
                        className="h-4 w-4 accent-brand rounded"
                      />
                      <span>保存并重算该岗位已有候选人</span>
                    </label>
                  )}
                  {saveMutation.isError && (
                    <span className="text-[13px] text-reject-ink">
                      {saveMutation.error.message}
                    </span>
                  )}
                  {notice && (
                    <span className="inline-flex items-center gap-1 text-[13px] font-medium text-pass-ink">
                      <Check className="h-4 w-4" strokeWidth={1.5} />
                      {notice}
                    </span>
                  )}
                </div>

                <div className="flex items-center gap-2">
                  {!creatingNew && activeJob && (
                    !confirmDelete ? (
                      <button
                        type="button"
                        onClick={() => setConfirmDelete(true)}
                        className="hm-btn-ghost text-ink-muted hover:text-reject-ink"
                      >
                        <Trash2 className="h-4 w-4" strokeWidth={1.5} />
                        <span>删除岗位</span>
                      </button>
                    ) : (
                      <div className="flex items-center gap-2">
                        <span className="text-[12.5px] text-reject-ink">会同步删除候选人，确认？</span>
                        <button
                          type="button"
                          onClick={() => deleteMutation.mutate()}
                          disabled={deleteMutation.isPending}
                          className="hm-btn-danger py-1.5 text-[12.5px]"
                        >
                          确认删除
                        </button>
                        <button
                          type="button"
                          onClick={() => setConfirmDelete(false)}
                          className="hm-btn-ghost py-1.5 text-[12.5px]"
                        >
                          取消
                        </button>
                      </div>
                    )
                  )}
                  <button
                    type="submit"
                    disabled={saveMutation.isPending || !weightSumOk}
                    className="hm-btn-primary"
                  >
                    {saveMutation.isPending
                      ? "保存中…"
                      : creatingNew
                        ? "创建岗位"
                        : "保存岗位规则"}
                  </button>
                </div>
              </div>
            </form>
          )}
        </section>
      </div>
    </div>
  );
}
