import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, CheckCircle2, PlugZap, XCircle } from "lucide-react";
import { api } from "../lib/api";

export default function SettingsPage() {
  const queryClient = useQueryClient();

  const { data: aiData } = useQuery({
    queryKey: ["ai", "settings"],
    queryFn: api.getAiSettings,
  });
  const { data: health } = useQuery({
    queryKey: ["system", "health"],
    queryFn: api.health,
  });

  const [enabled, setEnabled] = useState(false);
  const [provider, setProvider] = useState("deepseek");
  const [model, setModel] = useState("deepseek-chat");
  const [apiBase, setApiBase] = useState("");
  const [testApiKey, setTestApiKey] = useState("");
  const [savedNotice, setSavedNotice] = useState("");
  const [testResult, setTestResult] = useState(null);

  useEffect(() => {
    if (!aiData?.settings) return;
    setEnabled(Boolean(aiData.settings.enabled));
    setProvider(aiData.settings.provider || "deepseek");
    setModel(aiData.settings.model || "deepseek-chat");
    setApiBase(aiData.settings.api_base || "");
  }, [aiData]);

  const providersMeta = aiData?.providers || {};

  const handleProviderChange = (nextProvider) => {
    setProvider(nextProvider);
    setTestResult(null);
    const meta = providersMeta[nextProvider];
    if (meta) {
      setModel(meta.default_model || "");
      setApiBase(meta.default_api_base || "");
    }
  };

  const saveMutation = useMutation({
    mutationFn: () =>
      api.updateAiSettings({
        enabled,
        provider,
        model,
        api_base: apiBase,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["ai", "settings"] });
      setSavedNotice("AI 复核默认配置已保存");
      setTimeout(() => setSavedNotice(""), 2400);
    },
  });

  const testMutation = useMutation({
    mutationFn: () =>
      api.testAiConnection({
        provider,
        model,
        api_base: apiBase,
        api_key: testApiKey,
      }),
    onSuccess: (data) => setTestResult(data),
    onError: (err) => setTestResult({ ok: false, message: err.message }),
  });

  const ocr = health?.ocr;

  return (
    <div className="p-4 sm:p-6 max-w-[920px] mx-auto space-y-5">
      <header className="space-y-1">
        <h1 className="text-[22px] sm:text-[24px] font-semibold tracking-[-0.02em] text-ink">
          系统状态与 AI 复核设置
        </h1>
        <p className="text-[13px] text-ink-muted">
          配置可选的 LLM 证据复核引擎（API Key 由服务端环境变量注入，不落盘），并查看本地/容器 OCR 运行依赖。
        </p>
      </header>

      {/* AI Reviewer Settings (flat hairline sections, zero nested cards) */}
      <section className="hm-sheet divide-y divide-line">
        <div className="p-5 space-y-1">
          <h2 className="text-[16px] font-semibold text-ink">AI 复核默认引擎</h2>
          <p className="text-[12.5px] text-ink-muted">
            关闭时系统仍可完全离线执行规则评分、风险识别、原文证据提取与面试追问生成。
          </p>
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            saveMutation.mutate();
          }}
          className="divide-y divide-line"
        >
          <div className="p-5 space-y-4">
            <label className="inline-flex items-center gap-2 text-[13.5px] font-medium text-ink cursor-pointer">
              <input
                type="checkbox"
                checked={enabled}
                onChange={(e) => setEnabled(e.target.checked)}
                className="h-4 w-4 accent-brand rounded"
              />
              <span>导入新简历时默认同步触发 AI 证据复核</span>
            </label>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div className="space-y-1">
                <label htmlFor="ai-provider" className="block text-[13px] font-medium text-ink">
                  模型提供方
                </label>
                <select
                  id="ai-provider"
                  value={provider}
                  onChange={(e) => handleProviderChange(e.target.value)}
                  className="hm-select w-full"
                >
                  <option value="deepseek">DeepSeek（OpenAI 兼容）</option>
                  <option value="openai">OpenAI</option>
                  <option value="openai_compatible">自定义 OpenAI 兼容端点</option>
                  <option value="mock">Mock 本地规则核验（免密钥）</option>
                </select>
              </div>

              <div className="space-y-1">
                <label htmlFor="ai-model" className="block text-[13px] font-medium text-ink">
                  模型名称
                </label>
                <input
                  id="ai-model"
                  type="text"
                  value={model}
                  onChange={(e) => setModel(e.target.value)}
                  placeholder="例如：deepseek-chat / gpt-4o-mini"
                  className="hm-input font-mono text-[13px]"
                />
              </div>
            </div>

            {provider !== "mock" && (
              <div className="space-y-1">
                <label htmlFor="ai-base" className="block text-[13px] font-medium text-ink">
                  API Base URL
                </label>
                <input
                  id="ai-base"
                  type="url"
                  value={apiBase}
                  onChange={(e) => setApiBase(e.target.value)}
                  placeholder="https://api.deepseek.com/v1"
                  className="hm-input font-mono text-[13px]"
                />
              </div>
            )}
          </div>

          {/* Flat Env Key Detection Band */}
          <div className="px-5 py-3.5 bg-paper-subtle/70 space-y-1.5 text-[12.5px]">
            <div className="font-medium text-ink-secondary">服务端环境变量密钥检测</div>
            <div className="flex flex-wrap gap-x-6 gap-y-1.5">
              {[
                ["deepseek", "DEEPSEEK_API_KEY"],
                ["openai", "OPENAI_API_KEY"],
              ].map(([key, envName]) => {
                const ok = Boolean(providersMeta[key]?.env_configured);
                return (
                  <span key={key} className="inline-flex items-center gap-1.5">
                    {ok ? (
                      <CheckCircle2 className="h-3.5 w-3.5 text-pass-ink" strokeWidth={1.5} />
                    ) : (
                      <XCircle className="h-3.5 w-3.5 text-ink-muted" strokeWidth={1.5} />
                    )}
                    <span className="font-mono">{envName}</span>
                    <span className={ok ? "text-pass-ink font-medium" : "text-ink-muted"}>
                      {ok ? "已配置" : "未配置"}
                    </span>
                  </span>
                );
              })}
            </div>
          </div>

          <div className="p-5 space-y-4">
            {provider !== "mock" && (
              <div className="space-y-1">
                <label htmlFor="ai-temp-key" className="block text-[13px] font-medium text-ink">
                  临时测试 API Key（选填，仅用于本次连通性测试，绝不入库）
                </label>
                <input
                  id="ai-temp-key"
                  type="password"
                  value={testApiKey}
                  onChange={(e) => setTestApiKey(e.target.value)}
                  placeholder="留空时自动使用服务端环境变量"
                  className="hm-input font-mono text-[13px]"
                />
              </div>
            )}

            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => {
                    setTestResult(null);
                    testMutation.mutate();
                  }}
                  disabled={testMutation.isPending}
                  className="hm-btn-secondary"
                >
                  <PlugZap className="h-4 w-4" strokeWidth={1.5} />
                  <span>{testMutation.isPending ? "测速中…" : "测试连通性"}</span>
                </button>
                <button
                  type="submit"
                  disabled={saveMutation.isPending}
                  className="hm-btn-primary"
                >
                  {saveMutation.isPending ? "保存中…" : "保存默认设置"}
                </button>
              </div>

              {savedNotice && (
                <span className="inline-flex items-center gap-1 text-[13px] font-medium text-pass-ink">
                  <Check className="h-4 w-4" strokeWidth={1.5} />
                  {savedNotice}
                </span>
              )}
            </div>

            {testResult && (
              <div
                role="status"
                className={`rounded-md border px-3 py-2 text-[13px] ${
                  testResult.ok
                    ? "border-pass-border bg-pass-bg text-pass-ink"
                    : "border-reject-border bg-reject-bg text-reject-ink"
                }`}
              >
                {testResult.message}
                {testResult.latency_ms !== undefined && testResult.ok && (
                  <span className="ml-2 tabular opacity-80">（{testResult.latency_ms} ms）</span>
                )}
              </div>
            )}
          </div>
        </form>
      </section>

      {/* OCR & Backend Runtime Diagnostics (flat hairline ledger, zero nested boxes) */}
      <section className="hm-sheet divide-y divide-line">
        <div className="p-5 flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-[16px] font-semibold text-ink">系统与 OCR 运行诊断</h2>
          {health && (
            <span className="font-mono text-[12px] text-ink-muted">
              HireMate API v{health.version} · SQLite {health.db}
            </span>
          )}
        </div>

        <div className="p-5 space-y-4">
          {!ocr ? (
            <div className="h-24 animate-pulse rounded bg-paper-subtle" />
          ) : (
            <>
              <dl className="divide-y divide-line border-y border-line">
                {[
                  ["图片简历 OCR（PNG / JPG）", ocr.image_ocr_available],
                  ["扫描版 PDF OCR 回退", ocr.pdf_ocr_available],
                  ["Tesseract 运行时", ocr.runtime?.tesseract],
                  ["PyMuPDF 渲染通道", ocr.dependencies?.pymupdf],
                ].map(([label, ready]) => (
                  <div
                    key={label}
                    className="flex items-center justify-between py-2.5 text-[13.5px]"
                  >
                    <dt className="text-ink">{label}</dt>
                    <dd
                      className={`inline-flex items-center gap-1.5 font-medium ${
                        ready ? "text-pass-ink" : "text-ink-muted"
                      }`}
                    >
                      {ready ? (
                        <CheckCircle2 className="h-4 w-4" strokeWidth={1.5} />
                      ) : (
                        <XCircle className="h-4 w-4" strokeWidth={1.5} />
                      )}
                      <span>{ready ? "可用" : "未就绪"}</span>
                    </dd>
                  </div>
                ))}
              </dl>

              {ocr.hints?.length > 0 && (
                <ul className="list-disc pl-5 text-[12.5px] text-ink-secondary space-y-1">
                  {ocr.hints.map((hint, idx) => (
                    <li key={idx}>{hint}</li>
                  ))}
                </ul>
              )}
            </>
          )}
        </div>
      </section>
    </div>
  );
}
