# HireMate v2 — Product Context

## Product Truth
- **Name**: HireMate（招聘初筛与候选人评估工作台）
- **Core Pipeline**: `JD 解析 → 简历解析/OCR → 五维规则评分与证据提取 → 可选 AI 复核（带反幻觉护栏）→ 人工终审`
- **Users**: 招聘官（HR）与用人部门面试官，以及通过个人作品集 `zenithy.art` 访问线上演示的访客。
- **Core Trust Invariant**: 规则引擎的五维分数（1–5 分）与硬门槛结论是唯一事实基线；AI 复核仅做证据核验、解释说明与追问建议，绝不直接篡改规则分数；人工终审拥有最终决定权。

## Audience & Usage Scene
- **Primary mode**: Operate（高效率、高可信度的办公桌面审阅工具）。
- **Environment**: 办公室内明亮环境下的桌面浏览器，兼顾平板与窄屏移动端查阅。
- **Key tasks**:
  1. 一键进入演示工作台或登录个人工作空间。
  2. 维护岗位 JD 与岗位模板/权重/门槛配置，并支持规则变更后一键重算。
  3. 批量上传（PDF/DOCX/TXT/图片 OCR）或粘贴简历，即时产出结构化初筛报告。
  4. 在主从分栏工作台快速对比候选人五维分数、原文证据、风险点、AI 复核意见和面试追问清单，并录入人工终审结论与备注。
  5. 导出岗位初筛表（UTF-8 CSV）。

## Assumptions (inferred from explicit user refactor brief)
- Light editorial-precision workspace palette suited for prolonged daytime resume reading.
- Restrained color strategy: tinted neutral ground, pure white reading sheets, single deep forest-teal accent for primary actions/selection, high-contrast semantic tones for pass/review/reject states.
- Code-led Operate surface with zero marketing hero bloat, zero nested cards, zero emoji icons, and tabular numerals across all scores and counts.
