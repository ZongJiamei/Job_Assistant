"""用户个人信息服务：处理UserProfile表的CRUD操作。"""

import ast
from typing import Optional
from sqlalchemy.orm import Session

from app.db.models import UserProfile


class UserProfileService:
    """用户个人信息服务。"""
    
    @staticmethod
    def get_user_profile(db: Session, user_id: int) -> Optional[UserProfile]:
        """读取用户个人信息"""
        return db.query(UserProfile).filter(
            UserProfile.user_id == user_id
        ).first()
    
    @staticmethod
    def create_user_profile(
        db: Session,
        user_id: int,
        target_job: Optional[str] = None,
        years_experience: Optional[str] = None,
        target_level: Optional[str] = None,
        target_skills: Optional[list[str]] = None,
        weak_topics: Optional[list[str]] = None,
    ) -> UserProfile:
        """创建用户个人信息"""
        profile = UserProfile(
            user_id=user_id,
            target_job=target_job,
            years_experience=years_experience,
            target_level=target_level,
            target_skills=target_skills or [],
            weak_topics=weak_topics or [],
        )
        db.add(profile)
        db.commit()
        db.refresh(profile)
        return profile
    
    @staticmethod
    def update_user_profile(
        db: Session,
        user_id: int,
        target_job: Optional[str] = None,
        years_experience: Optional[str] = None,
        target_level: Optional[str] = None,
        target_skills: Optional[list[str]] = None,
        weak_topics: Optional[list[str]] = None,
    ) -> Optional[UserProfile]:
        """更新用户个人信息（仅更新非None字段）"""
        profile = db.query(UserProfile).filter(
            UserProfile.user_id == user_id
        ).first()
        
        if not profile:
            return None
        
        if target_job is not None:
            profile.target_job = target_job
        if years_experience is not None:
            profile.years_experience = years_experience
        if target_level is not None:
            profile.target_level = target_level
        if target_skills is not None:
            profile.target_skills = target_skills
        if weak_topics is not None:
            profile.weak_topics = weak_topics
        
        db.commit()
        db.refresh(profile)
        return profile
    
    @staticmethod
    def delete_user_profile(db: Session, user_id: int) -> bool:
        """删除用户个人信息"""
        profile = db.query(UserProfile).filter(
            UserProfile.user_id == user_id
        ).first()
        
        if not profile:
            return False
        
        db.delete(profile)
        db.commit()
        return True
    
    @staticmethod
    def get_profile_dict(db: Session, user_id: int) -> dict:
        """读取用户信息转字典（缺失字段使用默认值）"""
        profile = db.query(UserProfile).filter(
            UserProfile.user_id == user_id
        ).first()
        
        return {
            "target_job": profile.target_job if profile and profile.target_job else "未指定",
            "years_experience": profile.years_experience if profile and profile.years_experience else "未指定",
            "target_level": profile.target_level if profile and profile.target_level else "未指定",
            "target_skills": profile.target_skills if profile and profile.target_skills else [],
            "weak_topics": profile.weak_topics if profile and profile.weak_topics else [],
        }
    
    @staticmethod
    def format_profile_for_injection(profile_dict: dict) -> dict:
        """格式化用户信息用于提示词注入（数组→中文顿号分隔文本）

        转换规则：["Python", "FastAPI"] → "Python、FastAPI"
        兼容三种输入：list、字符串形式的列表（如 "['Python', 'FastAPI']"）、普通文本。
        """
        def _as_text(value) -> str:
            # 1) 已经是 list/tuple
            if isinstance(value, (list, tuple)):
                items = [str(x).strip() for x in value if str(x).strip()]
                return "、".join(items) if items else "未指定"
            # 2) 字符串
            if isinstance(value, str):
                text = value.strip()
                if not text:
                    return "未指定"
                # 形如 "['Python', 'FastAPI']" / '["Python", "FastAPI"]'
                if text.startswith("[") and text.endswith("]"):
                    try:
                        parsed = ast.literal_eval(text)
                        if isinstance(parsed, (list, tuple)):
                            items = [str(x).strip() for x in parsed if str(x).strip()]
                            return "、".join(items) if items else "未指定"
                    except (ValueError, SyntaxError):
                        pass
                return text
            return "未指定"

        return {
            "target_job": str(profile_dict.get("target_job") or "未指定"),
            "years_experience": str(profile_dict.get("years_experience") or "未指定"),
            "target_level": str(profile_dict.get("target_level") or "未指定"),
            "target_skills": _as_text(profile_dict.get("target_skills")),
            "weak_topics": _as_text(profile_dict.get("weak_topics")),
        }
