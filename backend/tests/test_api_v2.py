"""End-to-end API tests for HireMate v2 (auth, CSRF, jobs, batch screening, AI review, human decision, export)."""

from __future__ import annotations

import io
from pathlib import Path

import pytest
from docx import Document
from fastapi.testclient import TestClient

from backend.hiremate.app import create_app
from backend.hiremate.config import Settings

SAMPLE_JD = (
    "职位名称：AI 产品经理实习生\n"
    "学历要求：本科及以上\n"
    "专业要求：计算机、人工智能、数据科学相关专业优先\n"
    "任职要求：熟练撰写 PRD，了解 LLM、Prompt、RAG，会使用 SQL 与数据分析。\n"
    "加分项：大模型项目经验、英语良好。"
)

STRONG_RESUME = (
    "姓名：林晓\n"
    "教育背景\n"
    "华东师范大学 计算机科学与技术 本科 2022.09-2026.06\n"
    "实习经历\n"
    "2025.06-2025.09 某AI公司 产品实习生，负责大模型知识库问答的需求分析与PRD撰写，设计 Prompt 评估方案，推动功能上线，问答准确率提升12%。\n"
    "项目经历\n"
    "2024.11-2025.01 AI招聘助手项目，主导需求拆解与原型设计（Figma），使用SQL和Python完成数据分析，转化率提升8%。\n"
    "专业技能\n"
    "SQL、Python、PRD、Figma、数据分析、大模型、Prompt、LLM、RAG"
)

WEAK_RESUME = (
    "姓名：王强\n"
    "教育背景\n"
    "某学院 市场营销 本科 2021.09-2025.06\n"
    "实习经历\n"
    "2024.07-2024.09 某公司 行政实习生，负责协助日常事务，配合同事整理资料。\n"
    "技能：Excel"
)


@pytest.fixture()
def client(tmp_path: Path) -> TestClient:
    db_file = tmp_path / "test_hiremate_v2.db"
    settings = Settings(
        db_path=str(db_file),
        jwt_secret="test-secret-key-for-hiremate-v2-unit-tests",
        secure_cookies=False,
        demo_enabled=True,
        allow_registration=True,
    )
    app = create_app(settings)
    with TestClient(app) as test_client:
        yield test_client


def _csrf_headers(client: TestClient) -> dict[str, str]:
    token = client.cookies.get("hm_csrf", "")
    assert token, "hm_csrf cookie should be present after login"
    return {"X-CSRF-Token": token}


def test_health_and_profiles_are_public(client: TestClient) -> None:
    health = client.get("/api/health")
    assert health.status_code == 200
    body = health.json()
    assert body["status"] == "ok"
    assert body["version"] == "2.0.0"
    assert body["db"] == "ok"
    assert body["demo_enabled"] is True
    assert "ocr" in body

    profiles = client.get("/api/profiles")
    assert profiles.status_code == 200
    keys = {p["key"] for p in profiles.json()["profiles"]}
    assert {"ai_pm", "general_pm", "data_analyst", "user_research", "default"} == keys


def test_demo_workspace_seeds_and_lists_jobs_and_candidates(client: TestClient) -> None:
    res = client.post("/api/auth/demo")
    assert res.status_code == 200
    assert res.json()["user"]["username"] == "demo"

    jobs_res = client.get("/api/jobs")
    assert jobs_res.status_code == 200
    jobs = jobs_res.json()["items"]
    assert len(jobs) == 3
    assert any(j["profile_key"] == "ai_pm" for j in jobs)

    cand_res = client.get("/api/candidates")
    assert cand_res.status_code == 200
    data = cand_res.json()
    assert data["summary"]["total"] == 6
    assert data["summary"]["pass_count"] >= 1
    assert data["summary"]["review_count"] >= 1
    assert data["summary"]["reject_count"] >= 1
    assert data["summary"]["advanced"] == 1


def test_auth_csrf_and_full_screening_workflow(client: TestClient) -> None:
    # Unauthenticated access is blocked
    assert client.get("/api/jobs").status_code == 401

    # Register & login
    reg = client.post(
        "/api/auth/register",
        json={"username": "hr_alice", "password": "strongpassword", "display_name": "Alice HR"},
    )
    assert reg.status_code == 201
    assert reg.json()["user"]["display_name"] == "Alice HR"

    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["user"]["username"] == "hr_alice"

    # Mutation without CSRF header fails with 403
    no_csrf = client.post("/api/jobs", json={"title": "AI PM", "raw_jd": SAMPLE_JD})
    assert no_csrf.status_code == 403

    headers = _csrf_headers(client)

    # Create job
    created_job = client.post(
        "/api/jobs",
        headers=headers,
        json={"title": "AI 产品经理实习生", "department": "AI产品部", "raw_jd": SAMPLE_JD},
    )
    assert created_job.status_code == 201
    job = created_job.json()["job"]
    assert job["profile_key"] == "ai_pm"
    job_id = job["id"]

    # Screen text candidate
    screened = client.post(
        f"/api/jobs/{job_id}/screen/text",
        headers=headers,
        json={"resume_text": STRONG_RESUME},
    )
    assert screened.status_code == 201
    cand = screened.json()["candidate"]
    assert cand["candidate_name"] == "林晓"
    assert cand["rule_decision"] == "推荐进入下一轮"
    assert cand["scores"]["overall"] >= 4
    assert cand["evidence"]
    cand_id = cand["id"]

    # Trigger grounded AI review (mock) and verify rule scores do NOT mutate
    orig_scores = dict(cand["scores"])
    reviewed = client.post(
        f"/api/candidates/{cand_id}/ai-review",
        headers=headers,
        json={"enabled": True, "provider": "mock"},
    )
    assert reviewed.status_code == 200
    rev_cand = reviewed.json()["candidate"]
    assert rev_cand["scores"] == orig_scores
    assert rev_cand["ai_review"]["status"] == "ok"
    assert rev_cand["ai_review"]["recommended_action"] == "proceed"

    # Human final decision
    decided = client.put(
        f"/api/candidates/{cand_id}/human-decision",
        headers=headers,
        json={"human_decision": "advance", "human_note": "约业务一面"},
    )
    assert decided.status_code == 200
    assert decided.json()["candidate"]["human_decision"] == "advance"
    assert decided.json()["candidate"]["human_reviewed_by"] == "Alice HR"

    # Batch upload (.txt + .docx + invalid .exe)
    docx_buf = io.BytesIO()
    doc = Document()
    for line in WEAK_RESUME.splitlines():
        doc.add_paragraph(line)
    doc.save(docx_buf)

    batch = client.post(
        f"/api/jobs/{job_id}/screen/files",
        headers=headers,
        files=[
            ("files", ("strong.txt", STRONG_RESUME.encode("utf-8"), "text/plain")),
            ("files", ("weak.docx", docx_buf.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")),
            ("files", ("bad.exe", b"nope", "application/octet-stream")),
        ],
    )
    assert batch.status_code == 201
    batch_body = batch.json()
    assert batch_body["processed_count"] == 2
    assert batch_body["error_count"] == 1
    assert batch_body["errors"][0]["filename"] == "bad.exe"

    # Update job thresholds and rescore existing candidates
    updated_job = client.put(
        f"/api/jobs/{job_id}",
        headers=headers,
        json={
            "scoring_overrides": {
                "profile": "ai_pm",
                "thresholds": {"pass_line": 5, "review_line": 4, "min_experience": 4, "min_skill": 4, "min_expression": 3},
            },
            "rescore_candidates": True,
        },
    )
    assert updated_job.status_code == 200
    assert updated_job.json()["job"]["resolved_scoring_config"]["thresholds"]["pass_line"] == 5

    # Export CSV (UTF-8 BOM)
    csv_res = client.get(f"/api/jobs/{job_id}/export.csv")
    assert csv_res.status_code == 200
    assert csv_res.content.startswith(b"\xef\xbb\xbf")
    assert "林晓" in csv_res.content.decode("utf-8-sig")

    # AI settings & mock connection test
    ai_put = client.put(
        "/api/ai/settings",
        headers=headers,
        json={"enabled": True, "provider": "mock", "model": "mock-reviewer", "api_base": ""},
    )
    assert ai_put.status_code == 200
    assert ai_put.json()["settings"]["provider"] == "mock"
    ping = client.post(
        "/api/ai/test-connection",
        headers=headers,
        json={"provider": "mock", "model": "mock-reviewer"},
    )
    assert ping.status_code == 200
    assert ping.json()["ok"] is True

    # Logout clears session
    out = client.post("/api/auth/logout", headers=headers)
    assert out.status_code == 200
    assert client.get("/api/auth/me").status_code == 401


def test_user_isolation(client: TestClient) -> None:
    # User A creates a job
    client.post("/api/auth/register", json={"username": "user_a", "password": "password123"})
    headers_a = _csrf_headers(client)
    job_id = client.post(
        "/api/jobs",
        headers=headers_a,
        json={"title": "User A Job", "raw_jd": SAMPLE_JD},
    ).json()["job"]["id"]
    client.post("/api/auth/logout", headers=headers_a)

    # User B cannot access User A's job
    client.post("/api/auth/register", json={"username": "user_b", "password": "password123"})
    assert client.get(f"/api/jobs/{job_id}").status_code == 404
    assert client.get("/api/jobs").json()["items"] == []
