# HireMate v2

规则可解释的招聘初筛与候选人评估工作台（FastAPI + SQLite + React）。

## 核心链路

1. **岗位 JD 解析与模板配置**：自动提取学历要求、专业偏好、必备技能与加分项；支持 5 套角色模板（AI 产品经理 / 通用产品经理 / 数据分析 / 用户研究 / 通用）及自定义四维权重、分数门槛与硬门槛，规则更新后支持一键重算。
2. **多格式简历解析与 OCR 回退**：支持单次最多 20 份简历批量上传（`.txt` / `.docx` / `.pdf` / `.png` / `.jpg` / `.jpeg`）或纯文本粘贴；扫描版 PDF 与图片简历自动触发 Pillow 图像预处理与 Tesseract OCR 回退，并输出清晰度评估。
3. **五维规则评分与原文证据**：按教育背景、相关经历、技能匹配、表达完整度与综合推荐度输出 1–5 分、风险等级（高/中/低）、原文证据摘录（`ev_1..ev_n`）及结构化面试追问清单。
4. **可选 AI 证据复核（反幻觉护栏）**：支持 DeepSeek、OpenAI、OpenAI 兼容端点与本地 Mock 模式；AI 仅核验原文证据并给出补充意见，**不会修改规则分数**；遇到低质量解析（`manual_first`）、编造引用 ID 或存在反证时自动保守降级为人工复核。
5. **人工终审与短名单导出**：在主从工作台快速记录推进面试 / 暂缓观察 / 确认淘汰与终审备注，支持导出岗位候选人 UTF-8 CSV。

## 仓库结构

```text
backend/
  main.py                  # FastAPI ASGI 入口
  Dockerfile               # Python 3.12 + Tesseract OCR + Poppler
  requirements.txt
  hiremate/
    app.py                 # 应用工厂与生命周期
    config.py              # 环境变量配置
    db.py                  # SQLite (WAL + FK) 引擎
    models.py              # SQLAlchemy 2.0 模型 (users / jobs / candidates / ai_settings)
    security.py            # PBKDF2-SHA256 密码哈希 + JWT Cookie + CSRF
    seed.py                # 演示工作空间与可选管理员初始化
    services.py            # 岗位/候选人评估/重算/终审业务服务
    api/                   # /api/health, /api/profiles, /api/auth, /api/jobs, /api/candidates, /api/ai
    screening/             # 纯规则解析、打分、风险、结论、面试建议、证据、OCR、AI 复核护栏
  tests/                   # 82 组历史金标准对齐测试 + API/护栏/网关测试
frontend/
  src/                     # React 18 + Vite + Tailwind CSS + TanStack Query
  public/fonts/            # 自托管 Source Sans 3 与 JetBrains Mono
  Dockerfile               # Node 20 build + Nginx 1.27
docker-compose.yml         # hiremate-api + hiremate-web + 共享网关 hiremate-caddy
Caddyfile                  # 共享网关配置（请勿随意改动）
docs/                      # 部署说明与风险分级说明
```

## 本地开发

### 后端

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate  |  Linux/macOS: source .venv/bin/activate
pip install -r backend/requirements.txt pytest httpx ruff
uvicorn backend.main:app --reload --port 8000
```

运行测试：

```bash
PYTHONPATH=. pytest backend/tests -q
```

### 前端

```bash
cd frontend
npm ci
npm run dev
```

前端默认运行在 `http://127.0.0.1:5173`，通过 Vite 代理转发 `/api` 到 `http://127.0.0.1:8000`。打开 `/login` 后可点击 **一键进入演示工作台** 体验内置的 3 个岗位与 6 份样例候选人档案。

## 部署说明

详见 [docs/deploy.md](docs/deploy.md)。注意根 `docker-compose.yml` 同时声明了全站共享网关 `hiremate-caddy`，日常更新 HireMate 应用容器时务必使用 `--no-deps hiremate-api hiremate-web`，避免中断网关或其他站点。
