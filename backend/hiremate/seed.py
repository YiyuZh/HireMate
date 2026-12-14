"""Demo workspace seeding and optional admin bootstrap."""

from __future__ import annotations

import secrets

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .config import Settings
from .models import Job, User
from .screening.ai_reviewer import AIReviewerConfig
from .security import hash_password
from .services import create_job, evaluate_and_save_candidate, record_human_decision

DEMO_USERNAME = "demo"

_DEMO_JOBS = [
    {
        "title": "AI 产品经理实习生",
        "department": "AI 应用产品部",
        "raw_jd": (
            "职位名称：AI 产品经理实习生\n"
            "学历要求：本科及以上\n"
            "专业要求：计算机、人工智能、数据科学、信息管理等相关专业优先\n"
            "岗位职责：\n"
            "1. 参与大模型问答与知识库产品的需求分析、竞品调研和方案设计。\n"
            "2. 撰写 PRD、流程图与原型（Figma / Axure），推动研发、算法与设计协同上线。\n"
            "3. 搭建核心指标看板并跟踪问答准确率、转化率，完成版本复盘。\n"
            "任职要求：\n"
            "1. 熟悉 LLM、Prompt 设计，了解 RAG 与 Agent 应用形态。\n"
            "2. 具备需求分析与 PRD 撰写能力，具备数据分析意识（SQL / Python 优先）。\n"
            "3. 良好的结构化思维与跨团队沟通协作能力。\n"
            "加分项：\n"
            "1. 有大模型项目经验或 AI 产品实习经历。\n"
            "2. 熟悉 A/B 测试与用户研究，英语读写良好。\n"
            "实习要求：每周到岗 4 天，连续 3 个月以上。"
        ),
        "candidates": [
            {
                "name": "林晓",
                "filename": "林晓_AI产品实习生.pdf",
                "file_type": "pdf",
                "human_decision": "advance",
                "human_note": "RAG 问答上线复盘与量化产出扎实，建议直接安排业务一面。",
                "text": (
                    "姓名：林晓\n"
                    "教育背景\n"
                    "华东师范大学 计算机科学与技术 本科 2022.09-2026.06\n"
                    "实习经历\n"
                    "2025.06-2025.09 某AI应用公司 产品实习生，负责大模型知识库问答的需求分析与PRD撰写，设计 Prompt 评估方案并协同算法推进功能上线，问答准确率提升12%。\n"
                    "2025.10-至今 某互联网平台 产品经理实习生，主导 Agent 工作流原型设计（Figma），完成竞品分析报告并复盘上线数据，转化率提升8%。\n"
                    "项目经历\n"
                    "2024.11-2025.01 AI招聘初筛助手项目，主导需求拆解与方案设计，使用SQL与Python分析实验数据，完成A/B测试，次日留存提升5%。\n"
                    "专业技能\n"
                    "SQL、Python、PRD、Figma、Axure、数据分析、大模型、Prompt、LLM、RAG\n"
                    "奖项：互联网+省赛二等奖\n"
                    "语言：英语 CET-6"
                ),
            },
            {
                "name": "刘洋",
                "filename": "刘洋_产品方向简历.docx",
                "file_type": "docx",
                "text": (
                    "姓名：刘洋\n"
                    "教育背景\n"
                    "南京邮电大学 信息管理与信息系统 本科 2022.09-2026.06\n"
                    "实习经历\n"
                    "2025.06-2025.08 某软件公司 产品实习生，参与需求分析与用户访谈，协助整理会议纪要和竞品调研文档。\n"
                    "项目经历\n"
                    "2024.09-2024.12 校园知识问答服务项目，参与需求拆解与大模型Prompt调研，整理功能清单。\n"
                    "技能：需求分析、用户研究、PRD、Excel、Prompt"
                ),
            },
            {
                "name": "王强",
                "filename": "王强_简历扫描件.png",
                "file_type": "png",
                "parse_method": "ocr",
                "text": (
                    "姓名：王强\n"
                    "教育背景\n"
                    "某学院 市场营销 本科 2021.09-2025.06\n"
                    "实习经历\n"
                    "2024.07-2024.09 某公司 行政实习生，负责协助部门日常事务，参与会议组织，配合同事完成资料整理。\n"
                    "2023.07-2023.08 某门店 店员，负责跟进客户咨询，协调排班。\n"
                    "技能：Excel、沟通协作"
                ),
            },
        ],
    },
    {
        "title": "数据分析实习生",
        "department": "商业智能与增长组",
        "raw_jd": (
            "职位名称：数据分析实习生\n"
            "学历要求：本科及以上，统计学、数学、计算机、数据科学相关专业优先\n"
            "任职要求：\n"
            "1. 熟练使用 SQL、Python、Excel 进行数据清洗、取数和统计分析。\n"
            "2. 理解业务指标体系与漏斗分析，做过 A/B 测试或完整数据分析项目。\n"
            "3. 能独立输出结构化分析报告与业务建议。\n"
            "加分项：机器学习、可视化看板经验、英语良好。\n"
            "实习要求：每周 4 天，连续 6 个月。"
        ),
        "candidates": [
            {
                "name": "周敏",
                "filename": "周敏_数据分析硕士.pdf",
                "file_type": "pdf",
                "text": (
                    "姓名：周敏\n"
                    "教育背景\n"
                    "上海财经大学 统计学 硕士 2023.09-2026.06\n"
                    "实习经历\n"
                    "2025.03-2025.08 某电商公司 数据分析实习生，负责用 SQL 搭建用户增长指标体系与看板，分析转化漏斗并输出分析报告，推动策略优化后转化率提升6%。\n"
                    "2024.07-2024.09 某咨询公司 数据实习生，使用 Python 完成 A/B测试 分析，形成业务结论与建议。\n"
                    "项目经历\n"
                    "2024.03-2024.06 零售销量预测项目，负责数据清洗与特征分析，完成报表与可视化，预测误差降低15%。\n"
                    "技能：SQL、Python、Excel、数据分析、A/B测试\n"
                    "语言：英语 CET-6"
                ),
            },
            {
                "name": "赵琳",
                "filename": "赵琳_运营转数据.txt",
                "file_type": "txt",
                "text": (
                    "姓名：赵琳\n"
                    "教育背景\n"
                    "某大学 广告学 本科 2022.09-2026.06\n"
                    "实习经历\n"
                    "2025.03-2025.06 某品牌 市场实习生，负责线下活动运营与社媒传播，参与拉新投放，活动曝光增长30%。\n"
                    "2024.07-2024.09 某机构 运营实习生，负责社群运营与活动执行，完成拉新目标。\n"
                    "技能：Excel、PPT、数据分析"
                ),
            },
        ],
    },
    {
        "title": "用户产品经理实习生",
        "department": "核心体验产品部",
        "raw_jd": (
            "岗位名称：产品经理实习生（用户产品）\n"
            "学历要求：本科及以上\n"
            "岗位职责：负责用户需求调研、竞品分析、原型设计与产品方案落地。\n"
            "任职要求：\n"
            "- 具备扎实的需求分析能力，能独立撰写 PRD。\n"
            "- 熟练使用 Axure 或 Figma 输出高保真原型。\n"
            "- 有用户研究与数据分析经验，关注留存与转化指标。\n"
            "加分项：独立上线过校园或开源产品，具备产品思维和结构化思维。"
        ),
        "candidates": [
            {
                "name": "何佳",
                "filename": "何佳_用户产品.pdf",
                "file_type": "pdf",
                "text": (
                    "姓名：何佳\n"
                    "教育背景\n"
                    "浙江大学 工商管理 本科 2021.09-2025.06\n"
                    "实习经历\n"
                    "2024.07-2024.12 某社交App 用户产品实习生，负责需求分析与PRD撰写，使用 Axure 输出原型，完成竞品分析，推动新功能上线并复盘，次日留存提升3%。\n"
                    "2024.03-2024.06 某教育公司 产品助理，参与用户访谈与A/B测试，输出产品方案。\n"
                    "项目经历\n"
                    "2023.09-2023.12 校园活动报名平台，主导需求拆解与产品方案设计，完成上线。\n"
                    "技能：PRD、Axure、Figma、需求分析、用户研究、数据分析、SQL"
                ),
            },
        ],
    },
]


def ensure_admin_user(db: Session, settings: Settings) -> User | None:
    if not settings.admin_username or not settings.admin_password:
        return None
    existing = db.scalar(select(User).where(User.username == settings.admin_username))
    if existing:
        return existing
    admin = User(
        username=settings.admin_username,
        display_name="系统管理员",
        password_hash=hash_password(settings.admin_password),
        role="admin",
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)
    return admin


def ensure_demo_workspace(db: Session) -> User:
    demo_user = db.scalar(select(User).where(User.username == DEMO_USERNAME))
    if demo_user is None:
        demo_user = User(
            username=DEMO_USERNAME,
            display_name="演示招聘官",
            password_hash=hash_password(secrets.token_urlsafe(24)),
            role="demo",
        )
        db.add(demo_user)
        db.commit()
        db.refresh(demo_user)

    job_count = db.scalar(select(func.count(Job.id)).where(Job.owner_id == demo_user.id)) or 0
    if job_count > 0:
        return demo_user

    mock_ai = AIReviewerConfig(enabled=True, provider="mock")
    for spec in _DEMO_JOBS:
        job = create_job(
            db,
            owner_id=demo_user.id,
            title=spec["title"],
            department=spec["department"],
            raw_jd=spec["raw_jd"],
        )
        for cand_spec in spec["candidates"]:
            candidate = evaluate_and_save_candidate(
                db,
                job=job,
                owner_id=demo_user.id,
                resume_text=cand_spec["text"],
                candidate_name=cand_spec["name"],
                source_filename=cand_spec["filename"],
                file_type=cand_spec.get("file_type", "text"),
                parse_method=cand_spec.get("parse_method", "text"),
                parse_quality="ok",
                parse_message="演示简历解析成功。",
                ai_config=mock_ai,
            )
            if cand_spec.get("human_decision"):
                record_human_decision(
                    db,
                    candidate,
                    reviewer=demo_user,
                    human_decision=cand_spec["human_decision"],
                    human_note=cand_spec.get("human_note", ""),
                )

    return demo_user
