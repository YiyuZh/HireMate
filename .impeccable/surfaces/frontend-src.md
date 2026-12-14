---
version: 1
slug: "frontend-src"
primary_target: "frontend/src"
related_targets: []
---

# HireMate v2 Workbench Surface Brief

- **Mode**: Operate (code-led)
- **Scope**: Complete HireMate v2 web application (`/login`, `/`, `/jobs`, `/import`, `/settings`)

## Direction contract

- **THESIS**: A calm, high-density recruiter decision ledger where every score sits beside its source resume evidence and human final decision, refusing card-grid dashboard fluff, nested sub-cards, and modal-heavy workflows.
- **OWN-WORLD**: Daylight mineral-alabaster canvas (`#F7F8F6`), full-height slate-mist navigation rail (`#EEF0EC`), pure white hairline-bordered reading sheets (`#FFFFFF` / `#E2E5DF`), deep graphite ink (`#161B18`), deep forest-teal primary accent (`#0F5A4A`), self-hosted `Source Sans 3` + CJK sans + `JetBrains Mono` typography, crisp `1.5px` `lucide-react` stroke icons, segmented 5-tick score bars, and tabular numerals across every metric.
- **STORY**: A visitor or recruiter opens HireMate, enters the seeded demo workspace in one click (or signs in), immediately scans ranked candidates alongside a full evidence-backed dossier, optionally triggers grounded AI review without mutating rule scores, records a human advance/hold/reject decision, exports job shortlists to CSV, or imports new resumes and tunes JD rules.
- **FIRST VIEWPORT**: On `/`, a full-height `216px` labeled desktop navigation rail (collapsing to a 4-column top tab bar with demo badge on mobile) frames a compact job-and-funnel toolbar with visible `导入简历` and `导出 CSV` controls above a master-detail split workbench (`348px` candidate queue on the left, full dossier with a genuinely sticky top human decision strip and 5-dimension score ledger on the right). On `/login`, a top-aligned two-column split pairs a concise 5-stage pipeline ledger with a direct one-click demo CTA and sign-in form (demo CTA first on mobile).
- **FORM**: Master-detail recruiter ledger, position 1, seed:54c9180730c31ff7.
- **FINISH**: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance.
