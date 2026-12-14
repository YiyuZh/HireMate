import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  BriefcaseBusiness,
  ClipboardCheck,
  FileUp,
  LogOut,
  SlidersHorizontal,
} from "lucide-react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { api } from "../lib/api";

const NAV_ITEMS = [
  { to: "/", label: "初筛工作台", shortLabel: "工作台", icon: ClipboardCheck, end: true },
  { to: "/jobs", label: "岗位与规则", shortLabel: "岗位", icon: BriefcaseBusiness },
  { to: "/import", label: "简历导入", shortLabel: "导入", icon: FileUp },
  { to: "/settings", label: "系统与 AI", shortLabel: "系统", icon: SlidersHorizontal },
];

export default function AppShell() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const { data: meData } = useQuery({
    queryKey: ["auth", "me"],
    queryFn: api.me,
    staleTime: 60_000,
    retry: false,
  });

  const logoutMutation = useMutation({
    mutationFn: api.logout,
    onSettled: () => {
      queryClient.clear();
      navigate("/login", { replace: true });
    },
  });

  const user = meData?.user;
  const isDemo = user?.role === "demo";

  return (
    <div className="min-h-screen bg-canvas text-ink lg:grid lg:grid-cols-[216px_minmax(0,1fr)]">
      {/* Desktop Full-Height Navigation Rail */}
      <aside className="hidden lg:block border-r border-line bg-rail">
        <div className="sticky top-0 h-screen flex flex-col justify-between px-3 py-4">
          <div className="space-y-6">
            <div className="flex items-center gap-2.5 px-2.5">
              <span
                className="inline-flex h-7 w-7 items-center justify-center rounded-md bg-brand text-[13px] font-semibold tracking-tight text-white"
                aria-hidden="true"
              >
                HM
              </span>
              <div className="min-w-0">
                <div className="text-[15px] font-semibold leading-tight tracking-[-0.01em] text-ink">
                  HireMate
                </div>
                <div className="text-[11.5px] text-ink-muted leading-tight">规则驱动招聘初筛</div>
              </div>
            </div>

            <nav aria-label="主导航" className="space-y-1">
              {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
                <NavLink
                  key={to}
                  to={to}
                  end={end}
                  className={({ isActive }) =>
                    `flex items-center gap-2.5 rounded-md px-2.5 py-2 text-[13.5px] font-medium transition-colors duration-150 ${
                      isActive
                        ? "bg-brand-soft text-brand border border-brand-border"
                        : "text-ink-secondary border border-transparent hover:bg-paper-subtle hover:text-ink"
                    }`
                  }
                >
                  <Icon className="h-4 w-4 shrink-0" strokeWidth={1.5} />
                  <span>{label}</span>
                </NavLink>
              ))}
            </nav>
          </div>

          <div className="border-t border-line pt-3 px-2">
            {user && (
              <div className="flex items-center justify-between gap-2">
                <div className="min-w-0">
                  <div className="truncate text-[13px] font-medium text-ink">
                    {user.display_name || user.username}
                  </div>
                  <div className="truncate text-[11.5px] text-ink-muted">
                    {isDemo ? "演示工作空间（样例）" : `@${user.username}`}
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => logoutMutation.mutate()}
                  disabled={logoutMutation.isPending}
                  className="inline-flex h-8 w-8 items-center justify-center rounded-md text-ink-secondary hover:bg-paper hover:text-ink transition-colors"
                  title="退出登录"
                  aria-label="退出登录"
                >
                  <LogOut className="h-4 w-4" strokeWidth={1.5} />
                </button>
              </div>
            )}
          </div>
        </div>
      </aside>

      {/* Mobile & Tablet Top Bar */}
      <div className="lg:hidden sticky top-0 z-30 border-b border-line bg-rail/95 backdrop-blur-sm">
        <div className="flex items-center justify-between gap-2 px-3.5 py-2">
          <div className="flex items-center gap-2 min-w-0">
            <span
              className="inline-flex h-6 w-6 shrink-0 items-center justify-center rounded bg-brand text-[12px] font-semibold text-white"
              aria-hidden="true"
            >
              HM
            </span>
            <span className="text-[14.5px] font-semibold tracking-[-0.01em] text-ink">
              HireMate
            </span>
            {isDemo && (
              <span className="rounded border border-line-strong bg-paper px-1.5 py-0.5 text-[11px] text-ink-secondary whitespace-nowrap">
                演示工作空间
              </span>
            )}
          </div>
          {user && (
            <button
              type="button"
              onClick={() => logoutMutation.mutate()}
              className="inline-flex shrink-0 items-center gap-1 rounded-md px-2 py-1 text-[12px] text-ink-secondary hover:bg-paper"
            >
              <LogOut className="h-3.5 w-3.5" strokeWidth={1.5} />
              <span>退出</span>
            </button>
          )}
        </div>
        <nav aria-label="移动端主导航" className="grid grid-cols-4 gap-1 px-2.5 pb-2">
          {NAV_ITEMS.map(({ to, label, shortLabel, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) =>
                `inline-flex items-center justify-center gap-1 rounded-md px-1.5 py-1.5 text-[12px] font-medium transition-colors ${
                  isActive
                    ? "bg-brand-soft text-brand border border-brand-border"
                    : "text-ink-secondary border border-transparent hover:bg-paper"
                }`
              }
            >
              <Icon className="h-3.5 w-3.5 shrink-0" strokeWidth={1.5} />
              <span className="sm:hidden">{shortLabel}</span>
              <span className="hidden sm:inline">{label}</span>
            </NavLink>
          ))}
        </nav>
      </div>

      {/* Main Content Workspace */}
      <main className="min-w-0">
        <Outlet />
      </main>
    </div>
  );
}
