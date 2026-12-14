import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowRight, CheckCircle2, FileSearch, ShieldCheck, Sliders, UserCheck } from "lucide-react";
import { useLocation, useNavigate } from "react-router-dom";
import { api } from "../lib/api";

const PIPELINE_STEPS = [
  {
    icon: Sliders,
    title: "岗位 JD 解析与模板配置",
    desc: "自动识别学历、专业、必备技能与加分项，支持自定义四维权重、推进门槛与硬门槛。",
  },
  {
    icon: FileSearch,
    title: "多格式简历提取与 OCR 回退",
    desc: "支持 TXT、DOCX、PDF 与图片简历批量导入，扫描件自动触发图像增强与 Tesseract OCR。",
  },
  {
    icon: CheckCircle2,
    title: "五维规则评分与原文证据",
    desc: "围绕教育、经历、技能、表达与综合匹配输出 1–5 分、风险分级、原文摘录与面试追问。",
  },
  {
    icon: ShieldCheck,
    title: "可选 AI 复核与反幻觉护栏",
    desc: "AI 仅核验原文证据并给出补充意见，绝不篡改规则分数；低质量或证据冲突自动降级。",
  },
  {
    icon: UserCheck,
    title: "人工终审与短名单导出",
    desc: "在主从工作台快速记录推进、暂缓或淘汰备注，一键导出岗位候选人初筛 CSV。",
  },
];

export default function LoginPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const queryClient = useQueryClient();
  const redirectTo = location.state?.from || "/";

  const [mode, setMode] = useState("login");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [errorMsg, setErrorMsg] = useState("");

  const { data: health } = useQuery({
    queryKey: ["system", "health"],
    queryFn: api.health,
    staleTime: 60_000,
    retry: false,
  });

  const handleSuccess = (data) => {
    queryClient.setQueryData(["auth", "me"], { user: data.user });
    navigate(redirectTo, { replace: true });
  };

  const demoMutation = useMutation({
    mutationFn: api.demoLogin,
    onSuccess: handleSuccess,
    onError: (err) => setErrorMsg(err.message),
  });

  const authMutation = useMutation({
    mutationFn: () =>
      mode === "login"
        ? api.login({ username, password })
        : api.register({ username, password, display_name: displayName }),
    onSuccess: handleSuccess,
    onError: (err) => setErrorMsg(err.message),
  });

  const handleSubmit = (e) => {
    e.preventDefault();
    setErrorMsg("");
    authMutation.mutate();
  };

  const demoEnabled = health?.demo_enabled ?? true;
  const allowRegister = health?.allow_registration ?? true;

  return (
    <div className="min-h-screen bg-canvas text-ink flex items-center justify-center p-4 sm:p-8">
      <div className="w-full max-w-[980px] hm-sheet overflow-hidden grid grid-cols-1 lg:grid-cols-[1.15fr_0.85fr]">
        {/* Left on Desktop / Second on Mobile: Product Pipeline Ledger */}
        <section className="order-2 lg:order-1 bg-rail/70 p-6 sm:p-8 lg:p-10 border-t lg:border-t-0 lg:border-r border-line flex flex-col justify-between gap-8">
          <div className="space-y-6">
            <div className="hidden lg:flex items-center gap-2.5">
              <span
                className="inline-flex h-8 w-8 items-center justify-center rounded-md bg-brand text-[14px] font-semibold tracking-tight text-white"
                aria-hidden="true"
              >
                HM
              </span>
              <span className="text-[16px] font-semibold tracking-[-0.01em] text-ink">
                HireMate
              </span>
            </div>

            <div className="space-y-2">
              <h1 className="hidden lg:block text-[26px] font-semibold tracking-[-0.025em] text-ink leading-snug">
                规则可解释的招聘初筛与评估工作台
              </h1>
              <h2 className="lg:hidden text-[16px] font-semibold text-ink">
                五步核心初筛链路
              </h2>
              <p className="text-[14px] text-ink-secondary leading-relaxed max-w-[46ch]">
                把岗位要求、简历解析、五维规则评分、原文证据与人工终审集中在同一页里，让每一次筛选判断都有据可查。
              </p>
            </div>

            <ol className="divide-y divide-line border-y border-line">
              {PIPELINE_STEPS.map(({ icon: Icon, title, desc }) => (
                <li key={title} className="py-3 flex items-start gap-3">
                  <Icon
                    className="h-4 w-4 text-brand shrink-0 mt-0.5"
                    strokeWidth={1.5}
                    aria-hidden="true"
                  />
                  <div className="min-w-0">
                    <div className="text-[13.5px] font-semibold text-ink">{title}</div>
                    <p className="text-[12.5px] text-ink-secondary leading-relaxed mt-0.5">
                      {desc}
                    </p>
                  </div>
                </li>
              ))}
            </ol>
          </div>

          <div className="text-[12px] text-ink-muted">
            规则分是唯一评分基线 · AI 复核只读辅助 · 人工终审定稿
          </div>
        </section>

        {/* Right on Desktop / First on Mobile: Demo Entry + Account Form */}
        <section className="order-1 lg:order-2 bg-paper p-6 sm:p-8 lg:p-10 flex flex-col lg:justify-start gap-6">
          <div className="lg:hidden space-y-1.5 pb-4 border-b border-line">
            <div className="flex items-center gap-2">
              <span
                className="inline-flex h-7 w-7 items-center justify-center rounded-md bg-brand text-[13px] font-semibold tracking-tight text-white"
                aria-hidden="true"
              >
                HM
              </span>
              <span className="text-[15px] font-semibold text-ink">HireMate</span>
            </div>
            <h1 className="text-[22px] font-semibold tracking-[-0.02em] text-ink leading-snug">
              规则可解释的招聘初筛与评估工作台
            </h1>
          </div>

          {demoEnabled && (
            <div className="space-y-2.5 pb-6 border-b border-line">
              <h2 className="text-[17px] font-semibold text-ink">快速体验演示空间</h2>
              <p className="text-[13px] text-ink-secondary leading-relaxed">
                内置 3 个典型校招/实习岗位与 6 份已评估候选人档案（样例数据），涵盖推荐、复核与淘汰样例，可直接操作筛选与人工终审。
              </p>
              <button
                type="button"
                onClick={() => {
                  setErrorMsg("");
                  demoMutation.mutate();
                }}
                disabled={demoMutation.isPending}
                className="hm-btn-primary w-full py-2.5 text-[14px]"
              >
                <span>{demoMutation.isPending ? "正在进入演示工作台…" : "一键进入演示工作台"}</span>
                <ArrowRight className="h-4 w-4" strokeWidth={1.5} />
              </button>
            </div>
          )}

          <div className="space-y-4">
            <div className="flex items-center justify-between gap-2">
              <h2 className="text-[17px] font-semibold text-ink">
                {mode === "login" ? "账号登录" : "创建个人空间"}
              </h2>
              {allowRegister && (
                <div className="inline-flex rounded-md border border-line bg-paper-subtle p-0.5 text-[12.5px]">
                  <button
                    type="button"
                    onClick={() => {
                      setMode("login");
                      setErrorMsg("");
                    }}
                    className={`rounded px-2.5 py-1 transition-colors ${
                      mode === "login"
                        ? "bg-paper text-ink font-medium"
                        : "text-ink-muted hover:text-ink"
                    }`}
                  >
                    登录
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setMode("register");
                      setErrorMsg("");
                    }}
                    className={`rounded px-2.5 py-1 transition-colors ${
                      mode === "register"
                        ? "bg-paper text-ink font-medium"
                        : "text-ink-muted hover:text-ink"
                    }`}
                  >
                    注册
                  </button>
                </div>
              )}
            </div>

            <form onSubmit={handleSubmit} className="space-y-3.5">
              <div className="space-y-1">
                <label htmlFor="hm-username" className="block text-[13px] font-medium text-ink">
                  用户名
                </label>
                <input
                  id="hm-username"
                  type="text"
                  required
                  autoComplete="username"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  placeholder="请输入用户名（字母、数字或下划线）"
                  className="hm-input"
                />
              </div>

              {mode === "register" && (
                <div className="space-y-1">
                  <label htmlFor="hm-display-name" className="block text-[13px] font-medium text-ink">
                    显示名称（选填）
                  </label>
                  <input
                    id="hm-display-name"
                    type="text"
                    value={displayName}
                    onChange={(e) => setDisplayName(e.target.value)}
                    placeholder="用于人工终审署名，如 张敏 HR"
                    className="hm-input"
                  />
                </div>
              )}

              <div className="space-y-1">
                <label htmlFor="hm-password" className="block text-[13px] font-medium text-ink">
                  密码
                </label>
                <input
                  id="hm-password"
                  type="password"
                  required
                  minLength={mode === "register" ? 6 : 4}
                  autoComplete={mode === "login" ? "current-password" : "new-password"}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder={mode === "register" ? "至少 6 位字符" : "请输入密码"}
                  className="hm-input"
                />
              </div>

              {errorMsg && (
                <div
                  role="alert"
                  className="rounded-md border border-reject-border bg-reject-bg px-3 py-2 text-[13px] text-reject-ink"
                >
                  {errorMsg}
                </div>
              )}

              <button
                type="submit"
                disabled={authMutation.isPending}
                className={`${demoEnabled ? "hm-btn-secondary" : "hm-btn-primary"} w-full py-2.5`}
              >
                {authMutation.isPending
                  ? mode === "login"
                    ? "登录中…"
                    : "创建中…"
                  : mode === "login"
                    ? "登录工作台"
                    : "注册并进入"}
              </button>
            </form>
          </div>
        </section>
      </div>
    </div>
  );
}
