---
name: HireMate
description: Daylight editorial-precision decision ledger for rule-driven resume screening, grounded evidence verification, and human final review.
colors:
  brand: "#0F5A4A"
  brand-hover: "#0B4639"
  brand-soft: "#E6F2EE"
  brand-border: "#B8D9CE"
  selection: "#D5EBE4"
  pass-ink: "#0D6846"
  pass-bg: "#E5F5EE"
  pass-border: "#B7E2CE"
  review-ink: "#8A4F06"
  review-bg: "#FEF3DF"
  review-border: "#F0D098"
  reject-ink: "#A12525"
  reject-bg: "#FDECEC"
  reject-border: "#F2BDBD"
  info-ink: "#23496D"
  info-bg: "#EAF2FA"
  info-border: "#C2D8EE"
  canvas: "#F7F8F6"
  rail: "#EEF0EC"
  paper: "#FFFFFF"
  paper-subtle: "#F3F5F2"
  line: "#E2E5DF"
  line-strong: "#CDD3CA"
  ink: "#161B18"
  ink-secondary: "#45504A"
  ink-muted: "#5E6A63"
typography:
  headline:
    fontFamily: "\"Source Sans 3\", \"PingFang SC\", \"Hiragino Sans GB\", \"Microsoft YaHei UI\", \"Noto Sans SC\", -apple-system, BlinkMacSystemFont, \"Segoe UI\", sans-serif"
    fontSize: "24px"
    fontWeight: 600
    lineHeight: 1.25
    letterSpacing: "-0.02em"
  title:
    fontFamily: "\"Source Sans 3\", \"PingFang SC\", \"Hiragino Sans GB\", \"Microsoft YaHei UI\", \"Noto Sans SC\", -apple-system, BlinkMacSystemFont, \"Segoe UI\", sans-serif"
    fontSize: "16px"
    fontWeight: 600
    lineHeight: 1.35
    letterSpacing: "-0.01em"
  body:
    fontFamily: "\"Source Sans 3\", \"PingFang SC\", \"Hiragino Sans GB\", \"Microsoft YaHei UI\", \"Noto Sans SC\", -apple-system, BlinkMacSystemFont, \"Segoe UI\", sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.55
    letterSpacing: "0em"
  ui:
    fontFamily: "\"Source Sans 3\", \"PingFang SC\", \"Hiragino Sans GB\", \"Microsoft YaHei UI\", \"Noto Sans SC\", -apple-system, BlinkMacSystemFont, \"Segoe UI\", sans-serif"
    fontSize: "13px"
    fontWeight: 500
    lineHeight: 1.45
    letterSpacing: "0em"
  label:
    fontFamily: "\"Source Sans 3\", \"PingFang SC\", \"Hiragino Sans GB\", \"Microsoft YaHei UI\", \"Noto Sans SC\", -apple-system, BlinkMacSystemFont, \"Segoe UI\", sans-serif"
    fontSize: "12px"
    fontWeight: 500
    lineHeight: 1.25
    letterSpacing: "0em"
  mono:
    fontFamily: "\"JetBrains Mono\", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
    fontSize: "12px"
    fontWeight: 500
    lineHeight: 1.5
    letterSpacing: "0em"
    fontFeature: "\"tnum\" 1"
rounded:
  tick: "2px"
  badge: "4px"
  md: "8px"
  lg: "12px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "12px"
  base: "16px"
  lg: "20px"
  xl: "24px"
  2xl: "40px"
components:
  button-primary:
    backgroundColor: "{colors.brand}"
    textColor: "{colors.paper}"
    typography: "{typography.ui}"
    rounded: "{rounded.md}"
    padding: "8px 14px"
  button-primary-hover:
    backgroundColor: "{colors.brand-hover}"
    textColor: "{colors.paper}"
  button-primary-disabled:
    backgroundColor: "{colors.rail}"
    textColor: "{colors.ink-muted}"
  button-secondary:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    typography: "{typography.ui}"
    rounded: "{rounded.md}"
    padding: "8px 14px"
  button-secondary-hover:
    backgroundColor: "{colors.paper-subtle}"
    textColor: "{colors.ink}"
  button-ghost:
    backgroundColor: "transparent"
    textColor: "{colors.ink-secondary}"
    typography: "{typography.ui}"
    rounded: "{rounded.md}"
    padding: "8px 14px"
  button-ghost-hover:
    backgroundColor: "{colors.rail}"
    textColor: "{colors.ink}"
  button-danger:
    backgroundColor: "{colors.reject-bg}"
    textColor: "{colors.reject-ink}"
    typography: "{typography.ui}"
    rounded: "{rounded.md}"
    padding: "8px 14px"
  input-text:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    typography: "{typography.body}"
    rounded: "{rounded.md}"
    padding: "8px 12px"
  select-field:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    typography: "{typography.ui}"
    rounded: "{rounded.md}"
    padding: "8px 12px"
  badge-pass:
    backgroundColor: "{colors.pass-bg}"
    textColor: "{colors.pass-ink}"
    typography: "{typography.label}"
    rounded: "{rounded.badge}"
    padding: "2px 8px"
  badge-review:
    backgroundColor: "{colors.review-bg}"
    textColor: "{colors.review-ink}"
    typography: "{typography.label}"
    rounded: "{rounded.badge}"
    padding: "2px 8px"
  badge-reject:
    backgroundColor: "{colors.reject-bg}"
    textColor: "{colors.reject-ink}"
    typography: "{typography.label}"
    rounded: "{rounded.badge}"
    padding: "2px 8px"
  badge-info:
    backgroundColor: "{colors.info-bg}"
    textColor: "{colors.info-ink}"
    typography: "{typography.label}"
    rounded: "{rounded.badge}"
    padding: "2px 8px"
  sheet:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    rounded: "{rounded.lg}"
    padding: "20px"
  nav-item:
    backgroundColor: "transparent"
    textColor: "{colors.ink-secondary}"
    typography: "{typography.ui}"
    rounded: "{rounded.md}"
    padding: "8px 10px"
  nav-item-active:
    backgroundColor: "{colors.brand-soft}"
    textColor: "{colors.brand}"
    typography: "{typography.ui}"
    rounded: "{rounded.md}"
    padding: "8px 10px"
  queue-row:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    padding: "12px 14px"
  queue-row-active:
    backgroundColor: "{colors.brand-soft}"
    textColor: "{colors.brand}"
    padding: "12px 14px"
  score-tick:
    backgroundColor: "{colors.line}"
    rounded: "{rounded.tick}"
    width: "20px"
    height: "8px"
---

# Design System: HireMate

## Overview

**Creative North Star: "The Daylight Decision Ledger"**

HireMate is a daytime desktop Operate workbench engineered for prolonged resume triage and auditable hiring judgment. Every surface behaves like a crisp printed dossier sheet resting on a cool mineral-tinted desk: pure white reading sheets framed by `1px` hairlines, quiet slate-mist navigation chrome, and deep graphite typography that holds clarity across hours of side-by-side candidate review. Information density stays intentionally high so five-dimension rule scores, verbatim resume evidence, risk checks, optional read-only AI guidance, and human final verdicts live together without tab-hunting or modal interruptions.

Color and geometry remain strictly subservient to decision trust. A single Deep Forest Teal accent signals interactive authority and active selection, while four high-contrast semantic palettes (spruce pass, ochre review, crimson reject, slate-navy info) belong exclusively to evaluation verdicts, risk grades, score ticks, and runtime readiness. The system explicitly refuses marketing hero bloat, card-grid dashboard fluff, nested sub-cards inside reading sheets, decorative drop shadows, and emoji/glyph icons.

**Key Characteristics:**
- Daylight mineral-tinted neutral ladder (`#F7F8F6` ground, `#EEF0EC` rail, `#FFFFFF` sheets, `#F3F5F2` recessed bands) built for bright office screens.
- Single Deep Forest Teal (`#0F5A4A`) interactive accent paired with WCAG AA-compliant semantic verdict triads (ink, wash, hairline border).
- Flat, zero-shadow architecture where `1px` hairlines and recessed tonal bands separate dossier sections without nested boxes.
- Self-hosted `Source Sans 3` + native CJK sans and `JetBrains Mono` typography with universal `tabular-nums` across every score, count, weight, and timestamp.
- Crisp `1.5px`-stroke vector icons (`lucide-react`) and segmented 5-tick semantic score bars replacing freeform gauges or emoji.

## Colors

A restrained daylight mineral palette anchored by one Deep Forest Teal action accent and four semantic evaluation triads, with every ink-on-surface pairing passing WCAG AA contrast (`>= 4.9:1`).

### Primary
- **Deep Forest Teal** (`#0F5A4A`): Primary CTAs (`导入简历`, `保存终审`, `一键进入演示工作台`), active navigation/tab text, focus indicators, text caret, form checkbox accent, brand monogram badge, evidence IDs (`EV-01`), and inline workspace links.
- **Deep Pine** (`#0B4639`): Hover fill for primary buttons (active press deepens further to `#08382E`).
- **Pale Sage Wash** (`#E6F2EE`): Active navigation item and funnel tab fill, selected candidate/job row tint (at `75%` opacity), jumped evidence row highlight (`80%` opacity), drag-over dropzone wash (`60%` opacity), parsed skill tags, and clickable evidence citation chips.
- **Soft Teal Hairline** (`#B8D9CE`): `1px` border framing active navigation items, active funnel tabs, parsed skill tags, and evidence citation chips.
- **Mint Selection Wash** (`#D5EBE4`): Document text-selection highlight (`::selection`) paired with Deep Graphite ink (`#161B18`).

### Secondary (Semantic Status Triads)
- **Spruce Pass Ink / Mint Pass Wash / Mint Pass Hairline** (`#0D6846` / `#E5F5EE` / `#B7E2CE`): Recommended-to-advance rule verdicts, low-risk badges, active "推进面试" human decision toggle, 4–5 score ticks, valid `100%` weight totals, OCR/env readiness checks, and save confirmations.
- **Ochre Review Ink / Warm Amber Wash / Ochre Review Hairline** (`#8A4F06` / `#FEF3DF` / `#F0D098`): Manual-review rule verdicts, medium-risk badges, active "暂缓观察" human decision toggle, 3/5 score ticks, weak-parse warnings, and AI guardrail abstain notices.
- **Crimson Reject Ink / Rose Reject Wash / Rose Reject Hairline** (`#A12525` / `#FDECEC` / `#F2BDBD`): Not-recommended rule verdicts, high-risk badges, active "确认淘汰" human decision toggle, 1–2 score ticks, opposing-evidence citation chips, danger confirmation buttons (hover `#F9DBDB`), invalid weight totals, and error alerts.
- **Slate Navy Info Ink / Ice Slate Wash / Ice Slate Hairline** (`#23496D` / `#EAF2FA` / `#C2D8EE`): AI evidence support-status chips (`证据充分`, `证据偏弱`, `存在反证`) to distinguish evidence backing from pass/fail verdicts.

### Neutral
- **Mineral Alabaster** (`#F7F8F6`): Global application canvas and workspace ground (`--hm-canvas`).
- **Slate Mist** (`#EEF0EC`): Persistent desktop left navigation rail, mobile sticky top bar (at `95%` opacity), login pipeline ledger pane (`70%` opacity), disabled primary button fill, ghost button hover fill, and evidence source tag fill.
- **Pure White Sheet** (`#FFFFFF`): Primary reading sheets (`.hm-sheet`), candidate/job list rows at rest, secondary button fill, and text/select field surfaces.
- **Soft Alabaster** (`#F3F5F2`): Recessed in-sheet bands—sticky human decision bar (`95%` opacity), overall score row (`70%` opacity), parsed JD summary (`70%` opacity), server env-key detection band (`70%` opacity), queue and table headers, segmented control tracks, skeleton placeholders, and list row hover tint.
- **Hairline Mist** (`#E2E5DF`): Standard `1px` structural borders on reading sheets, rail dividers, internal section dividers (`divide-y`), empty score ticks, and inactive disabled secondary borders (`--hm-line`).
- **Control Hairline** (`#CDD3CA`): Stronger `1px` border defining interactive boundaries on text inputs, selects, secondary buttons, inactive decision toggles, dashed upload dropzone, and mobile demo badge (input/select hover darkens to `#AEB6AB`).
- **Deep Graphite** (`#161B18`): Primary headings, candidate names, resume evidence excerpts, form labels, input text, and score numerals (`--hm-ink`).
- **Slate Graphite** (`#45504A`): Secondary body prose, score rationale lines, bullet lists, default navigation/tab labels, and raw resume preview text.
- **Muted Mineral** (`#5E6A63`): Metadata, timestamps, counts, helper copy, field placeholders, disabled text, and quiet secondary actions.

### Named Rules
**The One Accent Rule.** Deep Forest Teal (`#0F5A4A`) is the sole interactive brand accent across the application. Semantic greens, ambers, reds, and slate-blues are strictly confined to evaluation conclusions, risk indicators, score ticks, and system diagnostics—never applied as decorative chrome or general callouts.

**The Three-Part Badge Triad Rule.** Every semantic status surface pairs its matching wash, `1px` hairline border, and high-contrast ink token (`*-bg` + `*-border` + `*-ink`, each exceeding `5.9:1` contrast) so status chips remain crisp on both `#FFFFFF` sheets and `#F3F5F2` recessed bands.

## Typography

**Display / Page Font:** Self-hosted `Source Sans 3` (variable WOFF2 `400–700`, Latin/Latin-Ext) paired with native CJK sans fallbacks (`PingFang SC`, `Hiragino Sans GB`, `Microsoft YaHei UI`, `Noto Sans SC`, system sans).
**Body Font:** Same `Source Sans 3` + CJK sans stack.
**Label / Mono Font:** Self-hosted `JetBrains Mono` (variable WOFF2 `400–700`, Latin/Latin-Ext) with `ui-monospace, SFMono-Regular, Menlo, Consolas, monospace` fallback.

**Character:** Compact, neutral, and editorial-technical. This Operate workbench intentionally omits oversized marketing display scales; hierarchy relies on tight weight and size steps (`12px` to `24px`, rising to `26px` only on the `/login` thesis H1), disciplined negative tracking on headings, and tabular numeral alignment.

### Hierarchy
- **Headline** (`600`, `24px` desktop / `22px` mobile, `line-height: 1.25`, `letter-spacing: -0.02em`): Top-level page titles (`/`, `/jobs`, `/import`, `/settings`), stepping to `26px` (`-0.025em`, `1.375` line-height) on the `/login` thesis headline and `22px` on the candidate dossier name and primary overall score (`4/5`).
- **Title** (`600`, `16px` across a `15.5px–17px` band, `line-height: 1.35`, `letter-spacing: -0.01em`): Major sheet and dossier section headers (`五维规则评分明细`, `简历原文证据摘录`, `编辑岗位`, `AI 复核默认引擎`, `快速体验演示空间`).
- **Body** (`400`, `14px` global base / `13.5px` dense dossier copy, `line-height: 1.55`): Explanatory prose, resume evidence excerpts, conclusion bullets, risk points, and interview follow-up questions; intro prose constrains measure to `46ch` on `/login`.
- **UI** (`500`, `13px`, `line-height: 1.45`): Action buttons, selects, form labels, table rows, desktop navigation items (`13.5px`), and funnel tabs (`12.5px` mobile / `13px` desktop).
- **Label** (`500`, `12px`, `line-height: 1.25`): Verdict/risk/decision badges, evidence tags, filter counts, mobile nav labels, and metadata (`11.5px` for compact queue sub-scores, timestamps, and rail subtitles).
- **Mono** (`500` / `400`, `12px` / `11.5px` inline / `13px` technical inputs, `line-height: 1.5`): Evidence identifiers (`EV-01`), source filenames, AI `provider/model` stamps, environment variable names (`DEEPSEEK_API_KEY`), API Base URLs, API version stamps, and raw resume `<pre>` transcripts.

### Named Rules
**The Tabular Metrics Rule.** Every numeric score (`4/5`), funnel count, candidate total, dimension weight percentage, file size, timestamp (`MM-DD HH:mm`), and latency figure applies `font-variant-numeric: tabular-nums` so numbers align vertically across queues and matrices without horizontal jitter.

**The Evidence-First Mono Rule.** `JetBrains Mono` is reserved exclusively for verifiable machine or document artifacts—evidence IDs, filenames, model slugs, environment keys, endpoints, and raw resume text—never for decorative labels or section kickers.

## Layout

HireMate uses a persistent desktop shell (`grid-cols-[216px_minmax(0,1fr)]` at `>= 1024px`) pairing a sticky full-viewport Slate Mist (`#EEF0EC`) left navigation rail with a scrollable Mineral Alabaster (`#F7F8F6`) main workspace. Below `1024px`, the rail collapses into a sticky translucent top bar (`bg-rail/95`, `4px` backdrop blur) housing the brand lockup, demo badge, sign-out control, and a 4-column equal-width navigation grid switching from full labels (`>= 640px`) to 2–3 character short labels (`< 640px`).

Workspace containers scale their maximum width to match task density rather than forcing a single column width:
- **Workbench (`/`)**: `1440px` max-width (`14px` mobile / `24px` desktop padding). A compact action header and bordered funnel-filter + search toolbar sit above a master-detail split (`348px` sticky candidate queue with independent vertical scroll `max-h-[calc(100vh-148px)]` beside a fluid candidate dossier, `16px` gap). Below `1024px`, a 2-column segmented switcher toggles cleanly between queue and dossier panes.
- **Jobs (`/jobs`)**: `1360px` max-width, `312px` job list beside a fluid rule editor sheet (`16px` gap).
- **Import (`/import`)**: `1040px` max-width, single-column upload/paste sheet stacked above a full-width results table sheet (`20px` vertical stack).
- **Settings (`/settings`)**: `920px` max-width, stacked AI configuration and OCR diagnostics sheets (`20px` vertical stack).
- **Login (`/login`)**: Centered `980px` max-width split sheet (`1.15fr` pipeline ledger on the left, `0.85fr` top-aligned demo CTA + auth form on the right; mobile reorders the demo CTA + auth form first).

Spacing follows a `4px` base grid: `4px` tight control/tick gaps, `8px` inline button/badge groups and vertical control padding, `12px` horizontal input padding and queue row vertical rhythm, `16px` grid gutters and mobile page margins, `20px` standard sheet internal section padding, `24px` desktop page margins and two-column dossier splits, and `40px` desktop login split padding. Breakpoints trigger at `sm` (`640px`), `lg` (`1024px`), and `xl` (`1280px`, splitting dossier conclusion reasons and risk checks into two columns).

## Elevation & Depth

HireMate is strictly flat by default: the shipped CSS contains zero `box-shadow` rules at rest, on hover, or on active states. Visual hierarchy and spatial separation come entirely from four calibrated daylight tonal planes (`#F7F8F6` canvas → `#EEF0EC` rail → `#FFFFFF` sheet → `#F3F5F2` recessed band) paired with `1px` Hairline Mist (`#E2E5DF`) and Control Hairline (`#CDD3CA`) borders.

Only two pinned sticky surfaces cross above scrolling content—the mobile navigation header (`z-30`, `#EEF0EC` at `95%` opacity) and the candidate dossier's sticky human decision strip (`z-20`, `#F3F5F2` at `95%` opacity)—both using a subtle `4px` frosted backdrop blur (`backdrop-blur-sm`) and a bottom hairline border instead of a drop shadow.

### Named Rules
**The Flat-By-Default Rule.** Surfaces carry zero drop shadows in any state. Separation is achieved through tonal contrast between canvas, rail, paper, and subtle bands plus `1px` solid hairlines; subtle `4px` backdrop blur is permitted solely on sticky translucent chrome bars.

**The Ledger Divider Rule.** Inside a Pure White reading sheet, sections stack with `1px` full-bleed horizontal dividers (`#E2E5DF`) and occasional recessed Soft Alabaster bands (`#F3F5F2`), never nested bordered cards inside cards.

## Shapes

Form language is crisp, utilitarian, and softly squared—avoiding both brutalist sharp `0px` corners and playful pill buttons. Four distinct corner radii encode structural scale:
- **Micro Bars (`2px`)**: Individual segments inside the 5-tick `ScoreTicks` indicator.
- **Badges & Inner Tabs (`4px`)**: Semantic status badges, risk/decision chips, parsed skill tags, evidence citation chips, source tags, segmented control inner buttons, and the compact `24px` mobile monogram badge.
- **Interactive Controls (`8px`)**: All button variants, text inputs, textareas, selects, desktop navigation links, funnel filter tabs, inline alert boxes, raw resume `<pre>` blocks, segmented control tracks, and the `28px`/`32px` desktop monogram badge.
- **Primary Sheets (`12px`)**: Outer reading sheets (`.hm-sheet`) and the dashed resume upload dropzone. (Scrollbar thumbs alone use full pill rounding `9999px` at `7px` width.)

Icons are exclusively `1.5px`-stroke `lucide-react` outlines sized at `14px` (inline metadata, compact buttons, mobile nav), `16px` (standard buttons, desktop nav, headers), and `24px` (file upload dropzone).

## Components

Every component is tactile through crisp hairline contrast and `150ms` color transitions (`cubic-bezier(0.4, 0, 0.2, 1)`), with all motion collapsing to `0.01ms` under `prefers-reduced-motion: reduce`.

### Buttons
Compact, hairline-disciplined action controls (`13px` weight `500`, `8px 14px` default padding, `6px` icon-to-label gap, `8px` radius, `150ms` color transition).
- **Primary**: Solid Deep Forest Teal (`#0F5A4A`) with pure white text (`#FFFFFF`). Hover shifts to Deep Pine (`#0B4639`); active press deepens to `#08382E`; disabled flattens to Slate Mist (`#EEF0EC`) fill, Muted Mineral (`#5E6A63`) text, and `1px` Control Hairline (`#CDD3CA`).
- **Secondary**: Pure White (`#FFFFFF`) fill, `1px` Control Hairline (`#CDD3CA`), Deep Graphite (`#161B18`) text. Hover tints to Soft Alabaster (`#F3F5F2`); active shifts to Slate Mist (`#EEF0EC`); disabled drops to `#F3F5F2` fill, `#5E6A63` text, `#E2E5DF` border.
- **Ghost**: Transparent at rest with Slate Graphite (`#45504A`) text; hover fills Slate Mist (`#EEF0EC`) with Deep Graphite (`#161B18`) text. Used for secondary dossier actions (`按当前岗位规则重算`, `复制全部问题`, inline cancel).
- **Danger**: Rose Reject Wash (`#FDECEC`) fill, `1px` Rose Reject Hairline (`#F2BDBD`), Crimson Reject Ink (`#A12525`) text; hover deepens fill to `#F9DBDB`. Appears only after an inline confirmation step (`确认删除`).
- **Focus**: Global `:focus-visible` renders a `2px solid #0F5A4A` outline with `2px` offset.

### Chips & Status Badges
Compact, single-line semantic tags (`4px` radius, `2px 8px` padding, `12px` weight `500`, `line-height: 1.25`, `1px` hairline border, `white-space: nowrap`).
- **Rule / Risk / Human Decision / AI Action Badges**: Use the Pass, Review, or Reject triad matching the verdict; pending human decisions fall back to Soft Alabaster (`#F3F5F2`) fill, `#E2E5DF` border, and `#5E6A63` ink.
- **AI Support Status Chips**: Use the Info triad (`#EAF2FA` / `#C2D8EE` / `#23496D`).
- **Evidence Citation & Skill Chips**: Use Pale Sage Wash (`#E6F2EE`), Soft Teal Hairline (`#B8D9CE`), and Deep Forest Teal (`#0F5A4A`) text (monospace `EV-01` chips underline on hover and smooth-scroll to the matching evidence row with a `200ms` highlight wash; opposing-evidence chips use the Reject triad).
- **Funnel Filter Tabs**: Horizontal tab strip (`8px` radius, `6px 10px` padding) combining label and tabular count; active state uses Pale Sage Wash (`#E6F2EE`), Soft Teal Hairline (`#B8D9CE`), and Deep Forest Teal (`#0F5A4A`), while inactive tabs stay transparent and tint to Slate Mist (`#EEF0EC`) on hover.

### Cards / Reading Sheets
Pure White (`#FFFFFF`) containers (`12px` radius, `1px solid #E2E5DF`, zero shadow).
- **Internal Structure**: Standard `20px` (`p-5`) section padding separated by `1px` `#E2E5DF` horizontal dividers (`divide-y`), with secondary diagnostic or control bands recessed in Soft Alabaster (`#F3F5F2`).
- **Candidate & Job List Rows**: Full-bleed rows inside a reading sheet (`12px 14px` padding, `1px` `#E2E5DF` bottom dividers). Hover tints to `#F3F5F2`; selected row fills with Pale Sage Wash at `75%` opacity (`#E6F2EE/75`) and shifts the primary title to Deep Forest Teal (`#0F5A4A`).

### Inputs / Fields
Clean white single-line controls (`8px` radius, `1px solid #CDD3CA`, `#FFFFFF` fill, Deep Graphite `#161B18` text, `#5E6A63` placeholder, `150ms` border transition).
- **Text Inputs & Textareas**: `8px 12px` padding, `13.5px` font size (`13px` compact variant inside the sticky decision bar and search bar; `JetBrains Mono` for technical model/URL/key fields). Hover darkens border to `#AEB6AB`; focus shifts border to Deep Forest Teal (`#0F5A4A`).
- **Selects**: `8px 12px` padding, `13px` font size, matching border hover and focus treatment.
- **Checkboxes**: Native `16px` (`h-4 w-4`) controls tinted with `accent-color: #0F5A4A`.
- **Upload Dropzone**: `12px` radius, `1px dashed #CDD3CA` on `#F3F5F2/60`, shifting to `#0F5A4A` border and `#E6F2EE/60` wash on drag-over.

### Navigation
- **Desktop Rail (`>= 1024px`)**: Fixed `216px` width, sticky full-height Slate Mist (`#EEF0EC`) surface with right `#E2E5DF` hairline. Brand lockup (`28px` `#0F5A4A` monogram badge + `HireMate` `15px` semibold) tops four stacked links (`8px 10px` padding, `8px` radius, `13.5px` medium, `16px` `1.5px`-stroke icons). Active route receives `#E6F2EE` fill, `#B8D9CE` border, and `#0F5A4A` text; user workspace summary and sign-out icon button anchor at the bottom above a `1px` top divider.
- **Mobile / Tablet Bar (`< 1024px`)**: Sticky `z-30` frosted Slate Mist header (`#EEF0EC/95`, `backdrop-blur-sm`) combining a compact top identity row with a 4-column tab strip (`6px` padding, `12px` medium, `14px` icons).

### Signature Component: Segmented 5-Tick Score Bar (`ScoreTicks`)
Replaces radial gauges and numeric-only pills with a deterministic 5-step horizontal bar (`role="img"`, `aria-label="评分 N / 5"`). Five `2px`-rounded segments sit `4px` apart (`14px × 6px` small in queues and matrices; `20px × 8px` medium). Filled steps up to the integer score (`1–5`) take semantic ink directly—Spruce Pass (`#0D6846`) for `4–5`, Ochre Review (`#8A4F06`) for `3`, Crimson Reject (`#A12525`) for `1–2`—while unfilled steps stay Hairline Mist (`#E2E5DF`). Always paired immediately with a `tabular-nums` fraction (`4/5`).

### Signature Component: Sticky Human Decision Strip
Pinned directly below the candidate identity header inside the dossier sheet (`sticky top-[82px] lg:top-0 z-20`, `#F3F5F2/95`, `backdrop-blur-sm`, `12px 20px` padding, bounded by sheet hairlines). Row 1 groups three semantic verdict toggle buttons (`推进面试`, `暂缓观察`, `确认淘汰`, `8px` radius, white bordered at rest and full semantic triad when selected) plus an inline reset link and last-reviewed metadata; Row 2 pairs a full-width note input with a right-aligned primary `保存终审` button disabled until dirty.

## Do's and Don'ts

### Do:
- **Do** rest Pure White reading sheets (`#FFFFFF`, `1px solid #E2E5DF`, `12px` radius) directly on the Mineral Alabaster ground (`#F7F8F6`) and separate internal sections with `1px` horizontal dividers or Soft Alabaster bands (`#F3F5F2`).
- **Do** enforce the One Accent Rule by reserving Deep Forest Teal (`#0F5A4A`) for interactive authority and pairing every evaluation status with its full WCAG AA semantic triad (`*-bg`, `*-border`, `*-ink`).
- **Do** apply `font-variant-numeric: tabular-nums` to every score, count, percentage, timestamp, and file size, and pair every 1–5 score readout with `ScoreTicks` where space allows.
- **Do** use `lucide-react` icons at `strokeWidth={1.5}` (`14px` or `16px` in controls, `24px` in empty upload zones) and reserve `JetBrains Mono` strictly for verifiable IDs, filenames, technical endpoints, and raw resume transcripts.
- **Do** preserve keyboard accessibility with visible Deep Forest Teal (`#0F5A4A`) focus outlines (`2px` outline, `2px` offset) and honor `prefers-reduced-motion: reduce`.
- **Do** keep candidate triage, rule editing, and destructive delete confirmations inline inside split workspaces rather than opening modal overlays.

### Don't:
- **Don't** nest bordered cards inside `.hm-sheet` containers; replace sub-cards with `1px` `#E2E5DF` row dividers or full-bleed `#F3F5F2` recessed bands.
- **Don't** add drop shadows (`box-shadow`) to sheets, buttons, inputs, or hover states; rely on tonal planes, `1px` hairlines, and `4px` frosted blur strictly on pinned sticky bars.
- **Don't** introduce marketing hero sections, oversized display headlines, uppercase eyebrow kickers, or emoji/Unicode glyph icons into workspace screens.
- **Don't** mix decorative brand colors into verdict badges or allow AI review UI to visually override or mutate the five-dimension rule score matrix.
- **Don't** use non-tabular proportional numerals in candidate queues, score tables, or job summary counts.
