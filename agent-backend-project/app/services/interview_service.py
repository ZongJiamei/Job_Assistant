"""面试创建服务：确认面试背景后创建正式面试记录。"""

from __future__ import annotations

import time
import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.core import raise_error
from app.db.models import ChatMessage, Interview
from app.schemas import InterviewBackgroundPayload
from app.services.interview_host_workflow_service import INTERVIEW_HOST_AGENT, InterviewHostWorkflowService
from app.services.session_service import SessionService
from app.services.voice_interview_service import VoiceInterviewService
from app.services.workflow_run_service import WorkflowRunService


PENDING_CONFIRMATION_STATUS = "pending_confirmation"
CONFIRMED_STATUS = "confirmed"


class InterviewService:
    """封装确认背景并创建面试的最小闭环逻辑。"""

    def __init__(self, db: Session):
        self.db = db

    def confirm_interview(
        self,
        user_id: int,
        session_id: int,
        run_id: str,
        background: InterviewBackgroundPayload,
    ) -> dict[str, Any]:
        """确认前端回传的背景信息，并创建面试入口消息和面试记录。"""
        SessionService.get_session_or_404(
            db=self.db,
            user_id=user_id,
            session_id=session_id,
            session_model=1,
        )
        run = WorkflowRunService.get_run_or_404(self.db, user_id, run_id)
        if run.session_id != session_id or run.workflow_type != INTERVIEW_HOST_AGENT:
            raise_error(code=400, message="面试确认记录与当前会话不匹配")
        if run.status != PENDING_CONFIRMATION_STATUS:
            raise_error(code=400, message="该面试背景已确认或状态不可确认")

        state = dict(run.state_json or {})
        final_background = background.model_dump()
        prompt_variables = self._background_to_prompt_variables(final_background)
        interview_prompt = InterviewHostWorkflowService(self.db)._build_interview_host_prompt(prompt_variables)
        opening_question = str(final_background["opening_question"]).strip()
        background_text = self._format_background_text(final_background)
        final_context = {
            **state,
            "background": final_background,
            "prompt_variables": prompt_variables,
            "interview_host_prompt": interview_prompt,
            "confirmed_at": int(time.time()),
        }

        message = ChatMessage(
            user_id=user_id,
            session_id=session_id,
            select_model=4,
            request_id=uuid.uuid4().hex,
            request_text=str(state.get("request_text") or "确认面试背景并进入语音面试"),
            response_text=background_text,
            request_segments=[],
            response_segments=[],
            response_payload=None,
            reference_sources=[],
            status=1,
            interview_id=None,
            file_extracted_text="",
        )
        self.db.add(message)
        self.db.flush()

        interview = Interview(
            user_id=user_id,
            session_id=session_id,
            message_id=message.id,
            qa_object=[],
            interview_host_prompt=interview_prompt,
            interview_duration=0,
            status=0,
        )
        self.db.add(interview)
        self.db.flush()

        message.interview_id = interview.id
        run.status = CONFIRMED_STATUS
        run.state_json = {**final_context, "interview_id": interview.id, "message_id": message.id}
        voice = VoiceInterviewService(self.db).start_voice_chat(
            interview=interview,
            user_id=user_id,
            opening_question=opening_question,
        )
        self.db.commit()
        self.db.refresh(interview)
        return {
            "interview_id": interview.id,
            "session_id": interview.session_id,
            "opening_question": opening_question,
            "voice": voice,
        }

    @staticmethod
    def _format_background_text(background: dict[str, str]) -> str:
        """把确认后的背景压成聊天历史中易读的入口摘要。"""
        return "\n".join([
            f"目标岗位：{background.get('target_job', '')}",
            f"面试等级：{background.get('target_level', '')}",
            f"经验年限：{background.get('years_experience', '')}",
            f"技能背景：{background.get('target_skills', '')}",
            f"项目经历：{background.get('project_experience', '')}",
            f"重点追问：{background.get('weak_topics', '')}",
            f"开场问题：{background.get('opening_question', '')}",
        ])

    @staticmethod
    def _background_to_prompt_variables(background: dict[str, str]) -> dict[str, Any]:
        """把前端单行文本背景转换成主考官提示词模板需要的变量。"""
        return {
            "target_job": background.get("target_job", ""),
            "target_level": background.get("target_level", ""),
            "target_skills": background.get("target_skills", ""),
            "weak_topics": background.get("weak_topics", ""),
            "opening_question": background.get("opening_question", ""),
        }
