"""过期资源清理服务：扫描过期记录并清理存储文件与元数据。"""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.logging_config import main_logger
from app.core.settings import settings
from app.db.models import Resource
from app.services.minio_storage_service import MinioStorageService


class ResourceCleanupService:
    """封装过期资源清理流程，供脚本或任务调度调用。"""

    @staticmethod
    def cleanup_expired_resources(db: Session, batch_size: int = 500) -> dict[str, int]:
        """
        清理过期资源：
        1) 查询 expire_time <= now 的资源；
        2) 先删除存储文件（MinIO 对象或本地 uploads/ 文件）；
        3) 再删除数据库元数据。
        """
        now = datetime.utcnow()
        deleted_count = 0
        failed_count = 0

        while True:
            stmt = (
                select(Resource)
                .where(Resource.expire_time.is_not(None), Resource.expire_time <= now)
                .order_by(Resource.id.asc())
                .limit(batch_size)
            )
            expired_resources = db.scalars(stmt).all()
            if not expired_resources:
                break

            for resource in expired_resources:
                try:
                    ResourceCleanupService._delete_original_file(resource.storage_path)
                    db.delete(resource)
                    db.commit()
                    deleted_count += 1
                except Exception as exc:
                    db.rollback()
                    failed_count += 1
                    main_logger.error(
                        "清理过期资源失败: resource_id={}, storage_path={}, error={}",
                        resource.id,
                        resource.storage_path,
                        str(exc),
                    )

        return {"deleted": deleted_count, "failed": failed_count}

    @staticmethod
    def _delete_original_file(storage_path: str) -> None:
        """删除原文件：兼容 minio:// 对象与本地 uploads/ 文件，跳过其他格式。"""
        # 本地模式下不再连接对象存储：历史 minio:// 记录只清理元数据，
        # 避免 MinIO 未启动时清理任务被异常卡住、反复重试同一批记录。
        if settings.storage_backend == "local" and MinioStorageService.is_minio_storage_path(storage_path):
            return
        MinioStorageService.delete_original_file(storage_path)
