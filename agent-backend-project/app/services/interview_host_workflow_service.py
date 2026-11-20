"""面试主考官工作流服务。"""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent.interview_host_agent import InterviewHostAgent
from app.core import raise_error
from app.db.models import KnowledgeChunk, Resource
from app.services.prompt_template_service import AGENT_CONFIG, prompt_template_manager
from app.services.session_service import SessionService
from app.services.workflow_run_service import WorkflowRunService


INTERVIEW_HOST_AGENT = "interview_host"
PENDING_CONFIRMATION_STATUS = "pending_confirmation"
BACKGROUND_KEYWORDS = ("岗位", "求职", "面试", "候选人", "经验", "年", "技能", "项目", "Java", "Python", "前端", "后端", "算法", "测试")
DEFAULT_INTERVIEW_HOST_PROMPT = """# 面试主考官Agent

你是面试的主持人，负责提问和交互。

目标岗位：{target_job}
用户等级：{target_level}
技能背景：{target_skills}

## 职责
1. 根据{target_job}提出核心面试问题
2. 根据{target_level}调整难度
3. 重点考察{weak_topics}相关能力

## 提问风格
- 每次只提一道问题，等待用户回答后再继续
- 根据上下文对话记录适时追问
- 用自然语言直接给出问题，不要包装成 JSON；"""


class InterviewHostWorkflowService:
    """串联读取最新简历、提取变量和注入主考官提示词。"""

    def __init__(self, db: Session, agent: InterviewHostAgent | None = None):
        self.db = db
        self.agent = agent or InterviewHostAgent()

    def start(
        self,
        user_id: int,
        session_id: int,
        request_text: str,
        provider: str = "deepseek",
    ) -> dict[str, Any]:
        """启动面试主考官准备工作流。"""
        SessionService.get_session_or_404(
            db=self.db,
            user_id=user_id,
            session_id=session_id,
            session_model=1,
        )

        clean_text = request_text.strip()
        resume = None
        if self._has_interview_background(clean_text):
            context_text = clean_text
            context_source = "request"
        else:
            resume, context_text = self._get_latest_resume_text(user_id)
            context_source = "latest_resume"

        try:
            prompt_variables = self.agent.extract_prompt_variables(
                resume_text=context_text,
                request_text=clean_text,
                provider=provider,
            )
            background = self._build_confirmation_background(prompt_variables)
            interview_prompt = self._build_interview_host_prompt(prompt_variables)
        except Exception as exc:
            raise_error(code=500, message=f"生成面试主考官上下文失败: {exc}")

        run = WorkflowRunService.create_run(
            db=self.db,
            user_id=user_id,
            session_id=session_id,
            workflow_type=INTERVIEW_HOST_AGENT,
            status=PENDING_CONFIRMATION_STATUS,
            state={
                "request_text": clean_text,
                "context_source": context_source,
                "resume_resource_id": resume.id if resume else None,
                "resume_file_name": resume.file_name if resume else None,
                "background": background,
                "prompt_variables": prompt_variables,
                "interview_host_prompt": interview_prompt,
            },
        )

        return {
            "run_id": run.run_id,
            "status": PENDING_CONFIRMATION_STATUS,
            "data": {
                "confirmation_required": True,
                "context_source": context_source,
                "resume_resource_id": resume.id if resume else None,
                "resume_file_name": resume.file_name if resume else None,
                "background": background,
            },
        }

    def _get_latest_resume_text(self, user_id: int) -> tuple[Resource, str]:
        """读取当前用户最新简历，并拼接知识切片正文。"""
        resume_stmt = (
            select(Resource)
            .where(
                Resource.user_id == user_id,
                Resource.resource_type == 0,
                Resource.doc_category == "resume",
            )
            .order_by(Resource.create_time.desc(), Resource.id.desc())
            .limit(1)
        )
        resume = self.db.scalar(resume_stmt)
        if not resume:
            raise_error(code=404, message="未找到当前用户的简历资源")

        chunk_stmt = (
            select(KnowledgeChunk.text)
            .where(KnowledgeChunk.resource_id == resume.id)
            .order_by(KnowledgeChunk.chunk_index.asc(), KnowledgeChunk.id.asc())
        )
        chunks = [text.strip() for text in self.db.scalars(chunk_stmt) if text and text.strip()]
        if not chunks:
            raise_error(code=404, message="未找到该简历的知识库正文")
        resume_text = "\n\n".join(chunks)
        return resume, resume_text

    @staticmethod
    def _has_interview_background(text: str) -> bool:
        """轻量判断用户是否已经提供面试背景，避免不必要的简历查询。"""
        clean_text = text.strip()
        if len(clean_text) < 10:
            return False
        hit_count = sum(1 for keyword in BACKGROUND_KEYWORDS if keyword.lower() in clean_text.lower())
        return hit_count >= 2

    def _build_interview_host_prompt(self, variables: dict[str, Any]) -> str:
        """读取面试主考官提示词模板，并注入简历提取变量。"""
        scene = AGENT_CONFIG[INTERVIEW_HOST_AGENT]["scene"]
        template = prompt_template_manager.get_full_prompt(INTERVIEW_HOST_AGENT, scene, self.db)
        if not template:
            template = DEFAULT_INTERVIEW_HOST_PROMPT

        values = {
            "target_job": str(variables.get("target_job") or "候选目标岗位"),
            "target_level": str(variables.get("target_level") or "中级"),
            "target_skills": self._join_values(variables.get("target_skills")),
            "weak_topics": self._join_values(variables.get("weak_topics")),
        }
        for key, value in values.items():
            template = template.replace("{" + key + "}", value)
        prompt = template.strip()
        return prompt

    def _build_confirmation_background(self, variables: dict[str, Any]) -> dict[str, str]:
        """把模型提取结果压成前端单行文本框可直接渲染的字符串。"""
        return {
            "target_job": str(variables.get("target_job") or "候选目标岗位"),
            "target_level": str(variables.get("target_level") or "中级"),
            "years_experience": str(variables.get("years_experience") or ""),
            "target_skills": self._join_values(variables.get("target_skills")),
            "project_experience": self._join_values(variables.get("project_experience")),
            "weak_topics": self._join_values(variables.get("weak_topics")),
            "opening_question": str(variables.get("opening_question") or "请先用两分钟介绍一下你最近做过的一个项目。"),
        }

    @staticmethod
    def _join_values(value: Any) -> str:
        if isinstance(value, list):
            return "、".join(str(item).strip() for item in value if str(item).strip())
        return str(value or "").strip()
