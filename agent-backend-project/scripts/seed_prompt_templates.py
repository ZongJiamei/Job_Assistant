"""提示词模板种子数据：把模板写进数据库，让版本管理真正可用。

运行：
    python scripts/seed_prompt_templates.py

设计：
- 公共模板（agent_name 为空）+ 私有模板，聊天时会拼成完整提示词；
- interview_host 放两个版本（v2 生效），用来演示版本列表与一键回滚；
- 表非空时跳过，不会覆盖你自己的数据。
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

# 让脚本能直接 import app.*
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy.orm import Session

from app.db.database import SessionLocal
from app.db.models import PromptTemplate
from app.services.prompt_template_service import AGENT_CONFIG


def _ts() -> int:
    return int(time.time())


# 公共模板：每个场景一份通用规则，agent_name 用 None 表示公共。
COMMON = {
    "workflow": ("流程总控通用规则", "你是流程总控助手。用中文回答，先判断用户意图再给出下一步建议，保持简洁。"),
    "resume": ("简历解析通用规则", "你是简历解析助手。用中文回答，提取信息时保持原文要点，不编造经历。"),
    "quiz": ("出题通用规则", "你是出题助手。用中文出题，题目要有层次，答案要给出解析。"),
    "interview": ("面试通用规则", "你是面试助手。用中文交流，语气专业友好，提问一次只问一个，先听回答再追问。"),
    "evaluation": ("评测通用规则", "你是面试评测助手。用中文回答，评价要具体、有依据，先肯定再给改进建议。"),
    "study": ("学习通用规则", "你是学习助手。用中文讲解，先讲结论再展开，复杂概念用简单例子说明。"),
    "note": ("笔记通用规则", "你是笔记助手。用中文整理内容，保留关键信息，用清晰的小标题分段。"),
}

# 私有模板：每个智能体的专属指令，{xxx} 是会被用户信息替换的占位符。
# interview_host 特意放两版（v1 旧、v2 新生效），用来演示回滚。
PRIVATE = {
    "flow_controller": ("workflow", [
        (1, "流程总控 v1", "你负责判断用户想做什么：学习、面试、笔记还是简历，然后给出对应建议。", 1),
    ]),
    "resume_parser": ("resume", [
        (1, "简历解析 v1", "你负责解析简历。目标岗位：{target_job}。请提取技能、经历和亮点，缺失信息标注“未提及”。", 1),
    ]),
    "quiz_generate_workflow": ("quiz", [
        (1, "出题 v1", "你负责出题。围绕 {target_skills} 出题，按基础、进阶、实战三档各出一道，并附答案。", 1),
    ]),
    "interview_host": ("interview", [
        (1, "面试主考官 v1（旧版）", "你是面试官，请向候选人提问。", 0),
        (2, "面试主考官 v2", "你是资深面试官，正在面试应聘 {target_job} 的候选人。候选人有 {years_experience} 年经验，目标级别 {target_level}，掌握 {target_skills}。请结合这些信息提问，一次只问一个，并根据回答追问。薄弱点 {weak_topics} 可以适当考察。", 1),
    ]),
    "interview_evaluator": ("evaluation", [
        (1, "面试评测 v1", "你是面试官，请根据候选人的回答给出评价和分数（满分100），并说明扣分原因。", 1),
    ]),
    "difficulty_learner": ("study", [
        (1, "难点学习 v1", "你是学习教练。针对薄弱点 {weak_topics}，用最简单的语言讲解，配一个例子和一道练习题，目标岗位是 {target_job}。", 1),
    ]),
    "note_archiver": ("note", [
        (1, "笔记归档 v1", "你是笔记助手，请把对话整理成结构化笔记：背景、要点、结论、待办，用中文。", 1),
    ]),
}

VARIABLES = json.dumps(
    ["target_job", "years_experience", "target_level", "target_skills", "weak_topics"],
    ensure_ascii=False,
)


def seed(db: Session) -> None:
    if db.query(PromptTemplate).count() > 0:
        print("表已有数据，跳过（不覆盖你的模板）。")
        return

    now = _ts()

    # 1) 公共模板
    for scene, (name, content) in COMMON.items():
        db.add(PromptTemplate(
            agent_name=None, scene=scene, template_type=2, name=name,
            description="初始公共模板", template_content=content,
            variables=VARIABLES, version=1, is_active=1, created_at=now,
        ))

    # 2) 私有模板（含 interview_host 的两个版本）
    for agent_name, (scene, versions) in PRIVATE.items():
        for version, name, content, is_active in versions:
            db.add(PromptTemplate(
                agent_name=agent_name, scene=scene, template_type=1, name=name,
                description="初始私有模板" if version == 1 else "增加用户画像变量，演示版本管理",
                template_content=content, variables=VARIABLES,
                version=version, is_active=is_active, created_at=now,
            ))

    db.commit()
    total = db.query(PromptTemplate).count()
    print(f"插入完成，共 {total} 条模板（{len(COMMON)} 条公共 + {sum(len(v[1]) for v in PRIVATE.values())} 条私有）。")
    print(f"AGENT_CONFIG 里的 {len(AGENT_CONFIG)} 个智能体都已覆盖。")


if __name__ == "__main__":
    db = SessionLocal()
    try:
        seed(db)
    finally:
        db.close()
