"""面试路由：确认创建面试与按 interview_id 查询面试记录。"""

from typing import Annotated

from fastapi import APIRouter, Depends, Path
from sqlalchemy.orm import Session

from app.core import StandardResponse, common_error_responses
from app.core.auth import get_current_user
from app.db import get_db
from app.db.models import User
from app.schemas import (
    InterviewConfirmRequest,
    InterviewConfirmResponse,
    InterviewDetailResponse,
    VoiceInterviewFinishRequest,
    VoiceInterviewFinishResponse,
)
from app.services.interview_service import InterviewService
from app.services.session_service import SessionService
from app.services.voice_interview_service import VoiceInterviewService

router = APIRouter()
# 统一数据库会话依赖类型，避免每个接口重复声明。
DBSession = Annotated[Session, Depends(get_db)]
# 统一当前登录用户依赖类型，确保数据按用户隔离。
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.post(
    "/confirm",
    response_model=StandardResponse,
    responses=common_error_responses,
    summary="确认面试背景并创建面试",
)
def confirm_interview(
    payload: InterviewConfirmRequest,
    db: DBSession,
    current_user: CurrentUser,
) -> StandardResponse:
    """前端确认可编辑背景后，创建正式面试并返回 interview_id。"""
    result = InterviewService(db).confirm_interview(
        user_id=current_user.id,
        session_id=payload.session_id,
        run_id=payload.run_id,
        background=payload.background,
    )
    data = InterviewConfirmResponse(**result)
    return StandardResponse(code=0, message="面试创建成功", data=data)


@router.get(
    "/{interview_id}",
    response_model=StandardResponse,
    responses=common_error_responses,
    summary="获取面试详情",
)
def get_interview_detail(
    interview_id: Annotated[int, Path(gt=0, description="面试记录ID，必须大于0")],
    db: DBSession,
    current_user: CurrentUser,
) -> StandardResponse:
    """按 interview_id 获取面试详情文本信息。"""
    interview = SessionService.get_interview_detail(
        db=db, user_id=current_user.id, interview_id=interview_id
    )
    data = InterviewDetailResponse(
        id=interview.id,
        session_id=interview.session_id,
        message_id=interview.message_id,
        qa_object=interview.qa_object,
        interview_duration=interview.interview_duration,
        status=interview.status,
        created_at=interview.created_at,
        updated_at=interview.updated_at,
    )
    return StandardResponse(code=0, message="面试详情获取成功", data=data)


@router.post(
    "/{interview_id}/voice/finish",
    response_model=StandardResponse,
    responses=common_error_responses,
    summary="结束语音面试并保存文本",
)
def finish_voice_interview(
    interview_id: Annotated[int, Path(gt=0, description="面试记录ID，必须大于0")],
    payload: VoiceInterviewFinishRequest,
    db: DBSession,
    current_user: CurrentUser,
) -> StandardResponse:
    """前端挂断时停止火山 RTC AI 任务，并把最终问答文本写入面试记录。"""
    result = VoiceInterviewService(db).finish_voice_chat(
        user_id=current_user.id,
        interview_id=interview_id,
        qa_object=payload.qa_object,
        interview_duration=payload.interview_duration,
    )
    data = VoiceInterviewFinishResponse(**result)
    return StandardResponse(code=0, message="语音面试已结束", data=data)
