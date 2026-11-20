"""语音面试服务：封装火山 RTC AI 对话启动、停止与文本落库。"""

from __future__ import annotations

import json
from typing import Any

from sqlalchemy.orm import Session

from app.core import raise_error
from app.core.settings import settings
from app.db.models import Interview
from app.utils.rtc_util import RTCUtil
from app.services.session_service import SessionService


RTC_SERVICE = "rtc"
RTC_HOST = "rtc.volcengineapi.com"
RTC_VERSION = "2025-06-01"
RTC_DEFAULT_WELCOME = "你好，我是你的AI面试官，我们开始面试吧。"


class VoiceInterviewService:
    """负责把已确认的 Interview 拉起为火山 RTC AI 语音面试。"""

    def __init__(self, db: Session):
        self.db = db
        self.sdk, self.api_exception = self._load_sdk()
        self.rtc_client = self._build_client()

    def start_voice_chat(
        self,
        *,
        interview: Interview,
        user_id: int,
        opening_question: str,
    ) -> dict[str, str]:
        """启动火山 RTC AI Bot，并返回前端入房参数。"""
        self._ensure_rtc_config()
        voice = self._build_voice_payload(interview.id, user_id)
        body = self._build_start_body(
            interview=interview,
            voice=voice,
            welcome=opening_question or RTC_DEFAULT_WELCOME,
        )
        resp = self._call("StartVoiceChat", body)
        self._raise_if_error("StartVoiceChat", resp)
        return voice

    def finish_voice_chat(
        self,
        *,
        user_id: int,
        interview_id: int,
        qa_object: list[dict],
        interview_duration: int,
    ) -> dict[str, int]:
        """停止火山 RTC AI Bot，并保存最终面试文本。"""
        interview = SessionService.get_interview_detail(
            db=self.db,
            user_id=user_id,
            interview_id=interview_id,
        )
        self._ensure_rtc_config()
        voice = self._build_voice_payload(interview.id, user_id)
        final_qa_object = list(qa_object or [])
        resp = self._call("StopVoiceChat", self._build_stop_body(interview.id, voice))
        self._raise_if_error("StopVoiceChat", resp)

        interview.qa_object = final_qa_object
        interview.interview_duration = interview_duration
        interview.status = 1
        self.db.commit()
        self.db.refresh(interview)
        return {
            "interview_id": interview.id,
            "interview_duration": interview.interview_duration,
            "status": interview.status,
        }

    @staticmethod
    def _build_voice_payload(interview_id: int, user_id: int) -> dict[str, str]:
        """统一生成前端入房参数与后端 StopVoiceChat 定位参数。"""
        if settings.rtc_app_key:
            room_id = VoiceInterviewService._room_id(interview_id)
            rtc_user_id = VoiceInterviewService._rtc_user_id(user_id)
            rtc_token = RTCUtil.generate_token(
                app_id=settings.rtc_app_id,
                app_key=settings.rtc_app_key,
                room_id=room_id,
                user_id=rtc_user_id,
                expire_seconds=settings.rtc_token_expire_seconds,
            )
        else:
            room_id = settings.rtc_room_id
            rtc_user_id = settings.rtc_user_id
            rtc_token = settings.rtc_token

        return {
            "app_id": settings.rtc_app_id,
            "room_id": room_id,
            "user_id": rtc_user_id,
            "bot_id": f"ai_interviewer_{interview_id}",
            "rtc_token": rtc_token,
        }

    def _build_start_body(
        self,
        *,
        interview: Interview,
        voice: dict[str, str],
        welcome: str,
    ) -> dict[str, Any]:
        prompt = interview.interview_host_prompt or "你是一个简洁友好的 AI 面试官，每次只提出一个问题。"
        return {
            "AppId": settings.rtc_app_id,
            "RoomId": voice["room_id"],
            "TaskId": self._task_id(interview.id),
            "AgentConfig": {
                "TargetUserId": [voice["user_id"]],
                "UserId": voice["bot_id"],
                "WelcomeMessage": welcome,
            },
            "Config": {
                "ASRConfig": {
                    "Provider": "volcano",
                    "ProviderParams": {"Mode": "bigmodel", "StreamMode": 0},
                    "VADConfig": {"SilenceTime": 3000, "AIVAD": True},
                    "InterruptConfig": {},
                },
                "LLMConfig": {
                    "Mode": "ArkV3",
                    "ModelName": settings.rtc_model_name,
                    "SystemMessages": [prompt],
                    "HistoryLength": 10,
                    "ThinkingType": "disabled",
                },
                "TTSConfig": {
                    "Provider": "volcano_bidirection",
                    "ProviderParams": {
                        "Credential": {"ResourceId": settings.rtc_tts_resource_id},
                        "VolcanoTTSParameters": json.dumps({
                            "req_params": {
                                "speaker": settings.rtc_tts_voice,
                                "audio_params": {"speech_rate": -5, "pitch_rate": -2},
                            }
                        }, ensure_ascii=False),
                    },
                },
                "SubtitleConfig": {"SubtitleMode": 1, "DisableRTSSubtitle": False},
                "InterruptMode": 0,
                "FunctionCallingConfig": {},
                "WebSearchAgentConfig": {},
                "MemoryConfig": {},
                "MusicAgentConfig": {},
            },
        }

    def _build_stop_body(self, interview_id: int, voice: dict[str, str]) -> dict[str, str]:
        return {
            "AppId": settings.rtc_app_id,
            "RoomId": voice["room_id"],
            "TaskId": self._task_id(interview_id),
        }

    def _call(self, action: str, body: dict[str, Any]) -> dict[str, Any]:
        try:
            result, status, _headers = self.rtc_client.do_call_with_http_info(
                self.sdk.UniversalInfo(
                    method="POST",
                    action=action,
                    service=RTC_SERVICE,
                    version=RTC_VERSION,
                    content_type="application/json",
                ),
                body,
                _request_timeout=(10, 30),
            )
            return {"Result": result, "_http_status": status}
        except self.api_exception as exc:
            try:
                return json.loads(exc.body) if exc.body else {"error": str(exc)}
            except Exception:
                return {"error": str(exc), "raw": exc.body}
        except Exception as exc:
            return {"error": f"unexpected: {exc}"}

    def _build_client(self):
        cfg = self.sdk.Configuration()
        cfg.ak = settings.volc_access_key
        cfg.sk = settings.volc_secret_key
        cfg.region = settings.volc_region
        cfg.host = RTC_HOST
        cfg.scheme = "https"
        return self.sdk.UniversalApi(self.sdk.ApiClient(cfg))

    @staticmethod
    def _load_sdk():
        try:
            import volcenginesdkcore
            from volcenginesdkcore.rest import ApiException

            return volcenginesdkcore, ApiException
        except ModuleNotFoundError:
            raise_error(code=500, message="缺少火山 RTC SDK 依赖，请安装 volcengine-python-sdk")

    @staticmethod
    def _task_id(interview_id: int) -> str:
        return f"voice_interview_{interview_id}"

    @staticmethod
    def _room_id(interview_id: int) -> str:
        return f"voice_interview_{interview_id}"

    @staticmethod
    def _rtc_user_id(user_id: int) -> str:
        return f"user_{user_id}"

    @staticmethod
    def _ensure_rtc_config() -> None:
        required = {
            "VOLC_ACCESS_KEY": settings.volc_access_key,
            "VOLC_SECRET_KEY": settings.volc_secret_key,
            "RTC_APP_ID": settings.rtc_app_id,
        }
        if not settings.rtc_app_key:
            required.update({
                "RTC_TOKEN": settings.rtc_token,
                "RTC_ROOM_ID": settings.rtc_room_id,
                "RTC_USER_ID": settings.rtc_user_id,
            })
        missing = [key for key, value in required.items() if not value]
        if missing:
            raise_error(code=500, message="火山 RTC 配置缺失: " + ", ".join(missing))

    @staticmethod
    def _raise_if_error(action: str, resp: dict[str, Any]) -> None:
        err = (resp.get("ResponseMetadata") or {}).get("Error") or resp.get("error")
        if err:
            raise_error(code=502, message=f"{action} 调用失败", detail=err)
