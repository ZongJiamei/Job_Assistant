"""学习工作流路由。"""

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Path
from sqlalchemy.orm import Session

from app.core import StandardResponse, common_error_responses
from app.core.auth import get_current_user
from app.core.rate_limit import rate_limit_dep
from app.db import get_db
from app.db.models import User
from app.schemas import (
    LearningWorkflowDetailResponse,
    LearningWorkflowStartRequest,
    LearningWorkflowStartResponse,
    LearningWorkflowSubmitRequest,
    LearningWorkflowSubmitResponse,
)
from app.services.learning_workflow_service import LearningWorkflowService
from app.services.orchestrator_service import OrchestratorService

router = APIRouter()
DBSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]
workflow_start_rate_limit = rate_limit_dep(
    limit=5, window_seconds=60, key_prefix="learning_workflow_start"
)


@router.post(
    "/start",
    response_model=StandardResponse,
    responses=common_error_responses,
    summary="启动学习测评工作流（教学保留）",
    dependencies=[Depends(workflow_start_rate_limit)],
)
def start_learning_workflow(
    payload: LearningWorkflowStartRequest,
    db: DBSession,
    current_user: CurrentUser,
) -> StandardResponse:
    """教学保留入口：前端主流程推荐通过 /agent/tasks/start 进入学习测评。"""
    state = LearningWorkflowService(db).start(
        user_id=current_user.id,
        session_id=payload.session_id,
        request_text=payload.request_text,
        question_count=payload.question_count,
        provider=payload.provider,
    )
    data = LearningWorkflowStartResponse(
        run_id=state["run_id"],
        status=state["status"],
        quiz=state["quiz"],
    )
    return StandardResponse(code=0, message="学习测评工作流启动成功", data=data)


@router.post(
    "/{run_id}/submit",
    response_model=StandardResponse,
    responses=common_error_responses,
    summary="提交学习测评答案",
)
def submit_learning_workflow_answer(
    run_id: Annotated[str, Path(min_length=1, max_length=64, description="工作流运行ID")],
    payload: LearningWorkflowSubmitRequest,
    background_tasks: BackgroundTasks,
    db: DBSession,
    current_user: CurrentUser,
) -> StandardResponse:
    """提交整套题答案，生成评分、薄弱点和点评。"""
    answers = [item.model_dump() for item in payload.answers]
    state = LearningWorkflowService(db).submit_answer(
        user_id=current_user.id,
        run_id=run_id,
        answers=answers,
    )
    handoff_result = OrchestratorService(db).dispatch_a2a_handoff(
        state,
        current_user.id,
        background_tasks=background_tasks,
    )
    data = LearningWorkflowSubmitResponse(
        run_id=state["run_id"],
        status=state["status"],
        score=state["score"],
        evaluation=state["evaluation"],
        weaknesses=state["weaknesses"],
        review=state["review"],
        next_agent=handoff_result.get("next_agent"),
        handoff_result=handoff_result,
    )
    return StandardResponse(code=0, message="学习测评答案提交成功", data=data)


@router.get(
    "/{run_id}",
    response_model=StandardResponse,
    responses=common_error_responses,
    summary="获取学习工作流状态",
)
def get_learning_workflow(
    run_id: Annotated[str, Path(min_length=1, max_length=64, description="工作流运行ID")],
    db: DBSession,
    current_user: CurrentUser,
) -> StandardResponse:
    """按 run_id 恢复当前学习工作流状态。"""
    state = LearningWorkflowService(db).get_run(current_user.id, run_id)
    data = LearningWorkflowDetailResponse(
        run_id=state["run_id"],
        status=state["status"],
        state=state,
    )
    return StandardResponse(code=0, message="学习工作流状态获取成功", data=data)
