import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.core.exceptions import AppException
from app.services.difficulty_learner_service import DIFFICULTY_LEARNER_AGENT
from app.services.interview_host_workflow_service import INTERVIEW_HOST_AGENT
from app.services.learning_workflow_service import LEARNING_WORKFLOW_TYPE
from app.services.orchestrator_service import (
    CHAT_ROUTE_TYPE,
    QUIZ_AGENT,
    WORKFLOW_ROUTE_RULES,
    WORKFLOW_ROUTE_TYPE,
    OrchestratorService,
)
from app.utils.intent_classifier import IntentMatch


def _service() -> OrchestratorService:
    return OrchestratorService(db=MagicMock())


def test_route_without_agent_uses_chat() -> None:
    result = _service().route(None, "帮我出题")
    assert result["route_type"] == CHAT_ROUTE_TYPE
    assert result["target_agent"] is None
    assert result["workflow_type"] is None


def test_route_unknown_agent_raises() -> None:
    with pytest.raises(AppException) as exc:
        _service().route("not_an_agent", "你好")
    assert exc.value.code == 400


@patch("app.services.orchestrator_service.classify_intent")
def test_similar_quiz_request_starts_quiz(classify_intent: MagicMock) -> None:
    classify_intent.return_value = IntentMatch(QUIZ_AGENT, 0.82)
    result = _service().route(QUIZ_AGENT, "帮我出5道Java题")
    assert result["route_type"] == WORKFLOW_ROUTE_TYPE
    assert result["target_agent"] == QUIZ_AGENT
    assert result["workflow_type"] == LEARNING_WORKFLOW_TYPE


@patch("app.services.orchestrator_service.classify_intent")
def test_negated_quiz_request_uses_chat_when_not_similar(classify_intent: MagicMock) -> None:
    classify_intent.return_value = IntentMatch(QUIZ_AGENT, 0.41)
    result = _service().route(QUIZ_AGENT, "不要出题")
    assert result["route_type"] == CHAT_ROUTE_TYPE
    assert result["target_agent"] == QUIZ_AGENT
    assert result["workflow_type"] is None


@patch("app.services.orchestrator_service.classify_intent")
def test_news_query_uses_chat_when_not_similar(classify_intent: MagicMock) -> None:
    classify_intent.return_value = IntentMatch(QUIZ_AGENT, 0.33)
    result = _service().route(QUIZ_AGENT, "帮我查询一下今天最新的新闻")
    assert result["route_type"] == CHAT_ROUTE_TYPE
    assert result["target_agent"] == QUIZ_AGENT
    assert result["workflow_type"] is None


@patch("app.services.orchestrator_service.classify_intent")
def test_other_workflow_intent_does_not_override_selected_agent(classify_intent: MagicMock) -> None:
    classify_intent.return_value = IntentMatch(QUIZ_AGENT, 0.84)
    result = _service().route(DIFFICULTY_LEARNER_AGENT, "帮我出一套选择题")
    assert result["route_type"] == CHAT_ROUTE_TYPE
    assert result["target_agent"] == DIFFICULTY_LEARNER_AGENT
    assert result["workflow_type"] is None
    examples = classify_intent.call_args.kwargs["examples"]
    assert examples == {DIFFICULTY_LEARNER_AGENT: WORKFLOW_ROUTE_RULES[DIFFICULTY_LEARNER_AGENT].intent_examples}


@patch("app.services.orchestrator_service.classify_intent")
def test_quiz_selection_does_not_override_to_difficulty(classify_intent: MagicMock) -> None:
    classify_intent.return_value = IntentMatch(DIFFICULTY_LEARNER_AGENT, 0.86)
    result = _service().route(QUIZ_AGENT, "这个知识点我没听懂，做成知识卡")
    assert result["route_type"] == CHAT_ROUTE_TYPE
    assert result["target_agent"] == QUIZ_AGENT
    assert result["workflow_type"] is None


@patch("app.services.orchestrator_service.classify_intent")
def test_interview_similar_request_starts_interview(classify_intent: MagicMock) -> None:
    classify_intent.return_value = IntentMatch(INTERVIEW_HOST_AGENT, 0.80)
    result = _service().route(INTERVIEW_HOST_AGENT, "开始面试吧")
    assert result["route_type"] == WORKFLOW_ROUTE_TYPE
    assert result["target_agent"] == INTERVIEW_HOST_AGENT


@patch("app.services.orchestrator_service.classify_intent")
def test_interview_smalltalk_uses_chat(classify_intent: MagicMock) -> None:
    classify_intent.return_value = IntentMatch(INTERVIEW_HOST_AGENT, 0.22)
    result = _service().route(INTERVIEW_HOST_AGENT, "你好")
    assert result["route_type"] == CHAT_ROUTE_TYPE
    assert result["target_agent"] == INTERVIEW_HOST_AGENT
    assert result["workflow_type"] is None


@patch("app.services.orchestrator_service.classify_intent")
def test_interview_host_does_not_override_to_quiz(classify_intent: MagicMock) -> None:
    classify_intent.return_value = IntentMatch(QUIZ_AGENT, 0.84)
    result = _service().route(INTERVIEW_HOST_AGENT, "帮我出一套选择题")
    assert result["route_type"] == CHAT_ROUTE_TYPE
    assert result["target_agent"] == INTERVIEW_HOST_AGENT
    examples = classify_intent.call_args.kwargs["examples"]
    assert examples == {INTERVIEW_HOST_AGENT: WORKFLOW_ROUTE_RULES[INTERVIEW_HOST_AGENT].intent_examples}


@patch("app.services.orchestrator_service.classify_intent")
def test_mismatched_workflow_label_falls_back_to_chat(classify_intent: MagicMock) -> None:
    classify_intent.return_value = IntentMatch(DIFFICULTY_LEARNER_AGENT, 0.61)
    result = _service().route(QUIZ_AGENT, "请把刚才那个概念讲清楚一点")
    assert result["route_type"] == CHAT_ROUTE_TYPE
    assert result["target_agent"] == QUIZ_AGENT


@patch("app.services.orchestrator_service.classify_intent")
@patch("app.services.orchestrator_service.StreamChatService")
@patch("app.services.orchestrator_service.InterviewHostWorkflowService")
def test_start_task_no_longer_hard_binds_interview(
    interview_cls: MagicMock,
    stream_cls: MagicMock,
    classify_intent: MagicMock,
) -> None:
    classify_intent.return_value = IntentMatch(INTERVIEW_HOST_AGENT, 0.18)
    stream_cls.stream_chat.return_value = "stream"
    result = _service().start_task(
        user_id=1,
        session_id=1,
        request_text="你好",
        select_model=0,
        session_model=1,
        agent_name=INTERVIEW_HOST_AGENT,
    )
    interview_cls.return_value.start.assert_not_called()
    stream_cls.stream_chat.assert_called_once()
    assert stream_cls.stream_chat.call_args.kwargs["agent_name"] is None
    assert stream_cls.stream_chat.call_args.kwargs["scene"] is None
    assert result == "stream"


@patch("app.services.orchestrator_service.classify_intent")
@patch("app.services.orchestrator_service.StreamChatService")
@patch("app.services.orchestrator_service.LearningWorkflowService")
def test_start_task_unrelated_quiz_request_uses_generic_chat(
    learning_cls: MagicMock,
    stream_cls: MagicMock,
    classify_intent: MagicMock,
) -> None:
    classify_intent.return_value = IntentMatch(QUIZ_AGENT, 0.29)
    stream_cls.stream_chat.return_value = "stream"
    result = _service().start_task(
        user_id=1,
        session_id=1,
        request_text="帮我查询一下今天最新的新闻",
        select_model=0,
        session_model=0,
        agent_name=QUIZ_AGENT,
    )
    learning_cls.return_value.start.assert_not_called()
    stream_cls.stream_chat.assert_called_once()
    assert stream_cls.stream_chat.call_args.kwargs["agent_name"] is None
    assert stream_cls.stream_chat.call_args.kwargs["scene"] is None
    assert result == "stream"


@patch("app.services.orchestrator_service.classify_intent")
@patch("app.services.orchestrator_service.StreamChatService")
def test_start_task_keeps_non_workflow_agent_prompt(
    stream_cls: MagicMock,
    classify_intent: MagicMock,
) -> None:
    stream_cls.stream_chat.return_value = "stream"
    result = _service().start_task(
        user_id=1,
        session_id=1,
        request_text="帮我看看这份简历",
        select_model=0,
        session_model=0,
        agent_name="resume_parser",
    )
    classify_intent.assert_not_called()
    stream_cls.stream_chat.assert_called_once()
    assert stream_cls.stream_chat.call_args.kwargs["agent_name"] == "resume_parser"
    assert stream_cls.stream_chat.call_args.kwargs["scene"] == "resume"
    assert result == "stream"


@patch("app.services.orchestrator_service.classify_intent")
@patch("app.services.orchestrator_service.DifficultyLearnerService")
@patch("app.services.orchestrator_service.LearningWorkflowService")
@patch("app.services.orchestrator_service.StreamChatService")
def test_start_task_keeps_selected_agent_when_other_workflow_matches(
    stream_cls: MagicMock,
    learning_cls: MagicMock,
    difficulty_cls: MagicMock,
    classify_intent: MagicMock,
) -> None:
    classify_intent.return_value = IntentMatch(QUIZ_AGENT, 0.88)
    stream_cls.stream_chat.return_value = "stream"
    result = _service().start_task(
        user_id=1,
        session_id=1,
        request_text="帮我出一套选择题",
        select_model=0,
        session_model=0,
        agent_name=DIFFICULTY_LEARNER_AGENT,
    )
    difficulty_cls.return_value.start.assert_not_called()
    learning_cls.return_value.start.assert_not_called()
    stream_cls.stream_chat.assert_called_once()
    assert result == "stream"
