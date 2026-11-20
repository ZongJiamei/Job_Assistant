"""轻量流程总控服务：先判断要不要走工作流，再决定开哪一条。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Union

from fastapi import BackgroundTasks
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core import raise_error
from app.core.logging_config import main_logger
from app.db import SessionLocal
from app.services.a2a_handoff_service import A2AHandoffService
from app.services.difficulty_learner_service import (
    DIFFICULTY_LEARNER_AGENT,
    DIFFICULTY_WORKFLOW_TYPE,
    DifficultyLearnerService,
)
from app.services.interview_host_workflow_service import (
    INTERVIEW_HOST_AGENT,
    InterviewHostWorkflowService,
)
from app.services.learning_workflow_service import LEARNING_WORKFLOW_TYPE, LearningWorkflowService
from app.services.prompt_template_service import AGENT_CONFIG
from app.services.stream_chat_service import StreamChatService
from app.utils.intent_classifier import classify_intent


CHAT_ROUTE_TYPE = "chat"
WORKFLOW_ROUTE_TYPE = "workflow"
QUIZ_AGENT = "quiz_generate_workflow"
INTENT_THRESHOLD = 0.58


@dataclass(frozen=True)
class WorkflowRouteRule:
    """工作流路由：只保留正向示例。"""

    workflow_type: str
    intent_examples: tuple[str, ...]


WORKFLOW_ROUTE_RULES: dict[str, WorkflowRouteRule] = {
    QUIZ_AGENT: WorkflowRouteRule(
        workflow_type=LEARNING_WORKFLOW_TYPE,
        intent_examples=(
            "帮我生成一套学习测评",
            "我想做个测试",
            "来个随堂小考",
            "检测一下我对这个知识点的掌握情况",
            "帮我出5道题",
            "出几道选择题",
            "生成测试题",
            "生成面试题",
            "给我出几道练习题",
        ),
    ),
    INTERVIEW_HOST_AGENT: WorkflowRouteRule(
        workflow_type=INTERVIEW_HOST_AGENT,
        intent_examples=(
            "开始面试吧",
            "请你当面试官问我",
            "来一场模拟面试",
            "你先提问，我来答",
            "对我进行技术面试",
        ),
    ),
    DIFFICULTY_LEARNER_AGENT: WorkflowRouteRule(
        workflow_type=DIFFICULTY_WORKFLOW_TYPE,
        intent_examples=(
            "这个知识点我没听懂",
            "帮我做成一张知识卡",
            "把这个难点可视化讲解一下",
            "生成一张知识卡和播客",
            "详细讲讲这个难点",
        ),
    ),
}


class OrchestratorService:
    """流程总控：只负责路由选择和启动对应服务，不承载具体业务节点。"""

    def __init__(self, db: Session):
        self.db = db

    def start_task(
        self,
        *,
        user_id: int,
        session_id: int,
        request_text: str,
        select_model: str,
        session_model: int = 0,
        agent_name: str | None = None,
        question_count: int | None = None,
        provider: str = "deepseek",
    ) -> Union[dict[str, Any], StreamingResponse]:
        """第一关未通过则走普通助手聊天；通过后再按第二关启动对应工作流。"""
        clean_text = request_text.strip()
        clean_agent_name = agent_name.strip() if agent_name else None
        route = self.route(clean_agent_name, clean_text)

        if route.get("route_type") == WORKFLOW_ROUTE_TYPE:
            target_agent = route.get("target_agent")
            if target_agent == QUIZ_AGENT:
                return self._start_quiz_workflow(
                    user_id=user_id,
                    session_id=session_id,
                    request_text=clean_text,
                    question_count=question_count,
                    provider=provider,
                )
            if target_agent == INTERVIEW_HOST_AGENT:
                return self._start_interview_workflow(
                    user_id=user_id,
                    session_id=session_id,
                    request_text=clean_text,
                    provider=provider,
                )
            if target_agent == DIFFICULTY_LEARNER_AGENT:
                return self._start_difficulty_workflow(
                    user_id=user_id,
                    session_id=session_id,
                    request_text=clean_text,
                    session_model=session_model,
                    provider=provider,
                )

        chat_agent, chat_scene = self._chat_prompt_identity(clean_agent_name)
        return StreamChatService.stream_chat(
            db=self.db,
            user_id=user_id,
            session_id=session_id,
            session_model=session_model,
            request_text=request_text,
            select_model=select_model,
            provider=provider,
            agent_name=chat_agent,
            scene=chat_scene,
        )

    def dispatch_a2a_handoff(
        self,
        state: dict[str, Any],
        user_id: int,
        background_tasks: BackgroundTasks | None = None,
    ) -> dict[str, Any]:
        """统一触发 A2A 接力派发；可选后台执行，避免接口同步等待下游 Agent。"""
        if background_tasks is None:
            return A2AHandoffService(self.db).dispatch(
                state.get("a2a_envelope"),
                context={"state": state, "user_id": user_id},
            )

        envelope = state.get("a2a_envelope") if isinstance(
            state, dict) else None
        if not isinstance(envelope, dict) or not envelope.get("next_agent"):
            return {"status": "skipped", "next_agent": None, "reason": "没有需要接力的下游 Agent"}

        background_tasks.add_task(
            self._dispatch_a2a_handoff_task, state, user_id)
        return {"status": "pending", "next_agent": envelope.get("next_agent"), "reason": "A2A 接力已提交后台执行"}

    @staticmethod
    def _dispatch_a2a_handoff_task(state: dict[str, Any], user_id: int) -> None:
        db = SessionLocal()
        try:
            OrchestratorService(db).dispatch_a2a_handoff(state, user_id)
        except Exception:
            main_logger.error("A2A 后台接力异常 run_id={}",
                              state.get("run_id"), exc_info=True)
        finally:
            db.close()

    def route(
        self,
        agent_name: str | None,
        request_text: str,
    ) -> dict[str, str | None]:
        """只确认当前选中的工作流；未命中则通用聊天，不改道其它工作流。"""
        if not agent_name:
            return self._chat_route(None)

        if agent_name not in AGENT_CONFIG:
            raise_error(code=400, message="未知智能体",
                        detail={"agent_name": agent_name})

        rule = WORKFLOW_ROUTE_RULES.get(agent_name)
        if rule is None:
            return self._chat_route(agent_name)

        intent_match = classify_intent(
            text=request_text,
            examples={agent_name: rule.intent_examples},
            threshold=INTENT_THRESHOLD,
            default_label=CHAT_ROUTE_TYPE,
        )
        if intent_match.label == agent_name and intent_match.score >= INTENT_THRESHOLD:
            return self._workflow_route(agent_name)
        return self._chat_route(agent_name)

    def _start_quiz_workflow(
        self,
        *,
        user_id: int,
        session_id: int,
        request_text: str,
        question_count: int | None,
        provider: str,
    ) -> dict[str, Any]:
        state = LearningWorkflowService(self.db).start(
            user_id=user_id,
            session_id=session_id,
            request_text=request_text,
            question_count=question_count,
            provider=provider,
        )
        return self._workflow_payload(QUIZ_AGENT, state, {"quiz": state["quiz"]})

    def _start_interview_workflow(
        self,
        *,
        user_id: int,
        session_id: int,
        request_text: str,
        provider: str,
    ) -> dict[str, Any]:
        state = InterviewHostWorkflowService(self.db).start(
            user_id=user_id,
            session_id=session_id,
            request_text=request_text,
            provider=provider,
        )
        return self._workflow_payload(INTERVIEW_HOST_AGENT, state, state.get("data", {}))

    def _start_difficulty_workflow(
        self,
        *,
        user_id: int,
        session_id: int,
        request_text: str,
        session_model: int,
        provider: str,
    ) -> dict[str, Any]:
        state = DifficultyLearnerService(self.db).start(
            user_id=user_id,
            session_id=session_id,
            request_text=request_text,
            session_model=session_model,
            provider=provider,
        )
        return self._workflow_payload(DIFFICULTY_LEARNER_AGENT, state, state.get("data", {}))

    @staticmethod
    def _workflow_payload(
        target_agent: str,
        state: dict[str, Any],
        data: dict[str, Any],
    ) -> dict[str, Any]:
        return {
            "route_type": WORKFLOW_ROUTE_TYPE,
            "target_agent": target_agent,
            "workflow_type": WORKFLOW_ROUTE_RULES[target_agent].workflow_type,
            "run_id": state["run_id"],
            "status": state["status"],
            "data": data,
        }

    @staticmethod
    def _workflow_route(target_agent: str) -> dict[str, str | None]:
        return {
            "route_type": WORKFLOW_ROUTE_TYPE,
            "target_agent": target_agent,
            "workflow_type": WORKFLOW_ROUTE_RULES[target_agent].workflow_type,
        }

    @staticmethod
    def _chat_prompt_identity(agent_name: str | None) -> tuple[str | None, str | None]:
        """未确认工作流时不用出题/面试/难点模板，走普通助手提示词。"""
        if not agent_name or agent_name in WORKFLOW_ROUTE_RULES:
            return None, None
        return agent_name, AGENT_CONFIG[agent_name]["scene"]

    @staticmethod
    def _chat_route(target_agent: str | None) -> dict[str, str | None]:
        return {
            "route_type": CHAT_ROUTE_TYPE,
            "target_agent": target_agent,
            "workflow_type": None,
        }
