"""难点讲解工作流：整理知识卡 → 文生图 + 播客音频 → 写入 resources 和聊天消息。"""

from __future__ import annotations

import uuid
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent.difficulty_learner_agent import DifficultyLearnerAgent
from app.agent.podcast_tts import generate_podcast_bytes
from app.agent.seedream import generate_image_bytes
from app.core import raise_error
from app.core.logging_config import main_logger
from app.db.models import ChatMessage, Interview, User
from app.services.minio_storage_service import MinioStorageService
from app.services.retry_service import RetryExecutor
from app.services.session_service import SessionService
from app.services.upload_service_minio import (
    ALLOWED_AUDIO_EXTENSIONS,
    ALLOWED_IMAGE_EXTENSIONS,
    STORAGE_SCENE_PERMANENT,
    UploadService,
)
from app.services.workflow_run_service import WorkflowRunService


DIFFICULTY_LEARNER_AGENT = "difficulty_learner"
DIFFICULTY_WORKFLOW_TYPE = "difficulty_card"
ENABLE_PODCAST = True  # 是否生成播客音频，改 False 即关闭


class DifficultyLearnerService:
    """编排难点讲解：一张知识卡图 + 一段播客音频，写入会话供前端渲染。"""

    def __init__(self, db: Session, agent: DifficultyLearnerAgent | None = None):
        self.db = db
        self.agent = agent or DifficultyLearnerAgent()

    def start(
        self,
        user_id: int,
        session_id: int,
        request_text: str,
        session_model: int = 0,
        provider: str = "deepseek",
    ) -> dict[str, Any]:
        """跑完抽点、出图、出音频并落库。学习室和面试间都可用。"""
        SessionService.get_session_or_404(
            db=self.db,
            user_id=user_id,
            session_id=session_id,
            session_model=session_model,
        )
        user = self.db.get(User, user_id)
        if user is None:
            raise_error(code=404, message="用户不存在")

        clean_text = request_text.strip()
        run_id = uuid.uuid4().hex
        state: dict[str, Any] = {
            "run_id": run_id,
            "user_id": user_id,
            "session_id": session_id,
            "request_text": clean_text,
            "status": "created",
        }
        run = WorkflowRunService.create_run(
            db=self.db,
            user_id=user_id,
            session_id=session_id,
            workflow_type=DIFFICULTY_WORKFLOW_TYPE,
            status="created",
            state=state,
            run_id=run_id,
        )

        try:
            card = RetryExecutor.run(
                state=state,
                node_name="prepare_card",
                operation=lambda: self.agent.prepare_card(
                    clean_text,
                    self._latest_interview_qa(user_id, session_id),
                    provider,
                ),
            )
            title = str(card.get("title") or "知识卡")
            image_prompt = DifficultyLearnerAgent.build_image_prompt(card)
            podcast_topic = DifficultyLearnerAgent.build_podcast_topic(card)
            state["card"] = card

            image_bytes, audio_bytes = self._generate_image_and_audio(
                state, image_prompt, podcast_topic
            )
            image = self._save_asset(
                user, image_bytes, f"knowledge_card_{run.run_id}.png", ALLOWED_IMAGE_EXTENSIONS
            )
            audio = self._try_save_audio(
                user, audio_bytes, f"knowledge_podcast_{run.run_id}.mp3")

            segments = [self._segment("image", image)]
            if audio:
                segments.append(self._segment("audio", audio, name="知识卡播客"))
                state["audio_resource_id"] = audio["resource_id"]

            state["resource_id"] = image["resource_id"]
            state["status"] = "completed"
            self._create_message(
                user_id=user_id,
                session_id=session_id,
                request_id=f"{run.run_id}:difficulty",
                request_text=clean_text,
                title=title,
                segments=segments,
            )
            WorkflowRunService.update_run(self.db, run, "completed", state)
        except Exception as exc:
            main_logger.error("知识卡生成失败 run_id={}", run.run_id, exc_info=True)
            WorkflowRunService.mark_failed(
                self.db, run, state, state.get(
                    "last_auto_retry_node") or "difficulty_card", str(exc)
            )
            raise_error(code=500, message=f"生成知识卡失败: {exc}")

        return {
            "run_id": run.run_id,
            "status": "completed",
            "data": {
                "type": "knowledge_card",
                "title": title,
                "resource_id": image["resource_id"],
                "image_url": image["url"],
                "audio_resource_id": audio["resource_id"] if audio else None,
                "audio_url": audio["url"] if audio else None,
            },
        }

    def _generate_image_and_audio(
        self,
        state: dict[str, Any],
        image_prompt: str,
        podcast_topic: str,
    ) -> tuple[bytes, bytes | None]:
        """出图硬依赖；播客失败不阻断知识卡。ENABLE_PODCAST=False 时只出图。"""

        def run_image() -> bytes:
            image_bytes, _ = RetryExecutor.run(
                state=state,
                node_name="generate_image",
                operation=lambda: generate_image_bytes(image_prompt),
            )
            return image_bytes

        def run_audio() -> bytes | None:
            audio_state: dict[str, Any] = {}
            try:
                audio_bytes, _ = RetryExecutor.run(
                    state=audio_state,
                    node_name="generate_podcast",
                    operation=lambda: generate_podcast_bytes(podcast_topic),
                )
                return audio_bytes
            except Exception as exc:
                state["podcast_error"] = str(exc)
                main_logger.warning("播客生成失败，知识卡继续：{}", exc)
                return None

        if not ENABLE_PODCAST:
            return run_image(), None

        with ThreadPoolExecutor(max_workers=2) as pool:
            image_future = pool.submit(run_image)
            audio_future = pool.submit(run_audio)
            return image_future.result(), audio_future.result()

    def _save_asset(
        self,
        user: User,
        file_bytes: bytes,
        file_name: str,
        allowed: dict[str, str],
    ) -> dict[str, Any]:
        ext = "." + file_name.rsplit(".", 1)[-1].lower()
        if ext not in allowed:
            ext = next(iter(allowed))
            file_name = f"{file_name.rsplit('.', 1)[0]}{ext}"
        resource, _ = UploadService.save_bytes(
            db=self.db,
            user=user,
            file_bytes=file_bytes,
            file_name=file_name,
            content_type=allowed[ext],
            storage_scene=STORAGE_SCENE_PERMANENT,
        )
        url = MinioStorageService.get_presigned_url(resource.storage_path)
        if not url:
            raise RuntimeError("资源已入库，但无法生成访问地址")
        return {"resource_id": resource.id, "url": url, "name": resource.file_name}

    def _try_save_audio(self, user: User, audio_bytes: bytes | None, file_name: str) -> dict[str, Any] | None:
        if not audio_bytes:
            return None
        try:
            return self._save_asset(user, audio_bytes, file_name, ALLOWED_AUDIO_EXTENSIONS)
        except Exception as exc:
            main_logger.warning("播客落库失败，知识卡继续：{}", exc)
            return None

    @staticmethod
    def _segment(kind: str, asset: dict[str, Any], name: str | None = None) -> dict[str, Any]:
        return {
            "type": kind,
            "name": name or asset["name"],
            "url": asset["url"],
            "resource_id": asset["resource_id"],
        }

    def _create_message(
        self,
        *,
        user_id: int,
        session_id: int,
        request_id: str,
        request_text: str,
        title: str,
        segments: list[dict[str, Any]],
    ) -> ChatMessage:
        """只存标题 + 附件段。前端靠 type=knowledge_card 和 segments 渲染。"""
        row = ChatMessage(
            user_id=user_id,
            session_id=session_id,
            select_model=1,
            request_id=request_id,
            request_text=request_text,
            response_text=title,
            request_segments=[],
            response_segments=segments,
            response_payload={"type": "knowledge_card", "title": title},
            status=0,
            interview_id=None,
            file_extracted_text="",
        )
        self.db.add(row)
        self.db.commit()
        return row

    def _latest_interview_qa(self, user_id: int, session_id: int) -> list[dict]:
        """同会话最近一场面试的问答，只给抽点用。"""
        stmt = (
            select(Interview.qa_object)
            .where(Interview.user_id == user_id, Interview.session_id == session_id)
            .order_by(Interview.id.desc())
            .limit(1)
        )
        qa_object = self.db.scalar(stmt)
        return qa_object if isinstance(qa_object, list) else []
