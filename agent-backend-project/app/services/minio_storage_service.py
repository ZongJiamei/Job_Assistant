"""存储通用服务：统一客户端、路径解析、上传与删除（MinIO / 本地磁盘）。"""

from pathlib import Path

from minio import Minio
from minio.error import S3Error

from app.core.settings import settings


class MinioStorageService:
    """统一封装存储常用操作，减少业务服务重复代码。"""

    @staticmethod
    def get_client() -> Minio:
        """创建 MinIO 客户端。"""
        return Minio(
            endpoint=settings.minio_endpoint,
            access_key=settings.minio_access_key,
            secret_key=settings.minio_secret_key,
            secure=settings.minio_secure,
        )

    @staticmethod
    def is_minio_storage_path(storage_path: str) -> bool:
        """判断路径是否为 minio://bucket/object_key 格式。"""
        return bool(storage_path and storage_path.startswith("minio://"))

    @staticmethod
    def is_local_storage_path(storage_path: str) -> bool:
        """判断路径是否为本地 uploads/ 相对路径。"""
        prefix = f"{settings.local_upload_dir}/"
        return bool(storage_path and storage_path.startswith(prefix))

    @staticmethod
    def parse_storage_path(storage_path: str) -> tuple[str, str]:
        """解析 minio://bucket/object_key 路径。"""
        if not MinioStorageService.is_minio_storage_path(storage_path):
            raise ValueError(f"非法 MinIO 存储路径: {storage_path}")
        path_body = storage_path[len("minio://") :]
        parts = path_body.split("/", 1)
        if len(parts) != 2 or not parts[0] or not parts[1]:
            raise ValueError(f"非法 MinIO 存储路径: {storage_path}")
        return parts[0], parts[1]

    @staticmethod
    def ensure_bucket_exists(client: Minio, bucket_name: str) -> None:
        """确保 bucket 存在，不存在时自动创建。"""
        if not client.bucket_exists(bucket_name):
            client.make_bucket(bucket_name)

    @staticmethod
    def put_object(
        client: Minio,
        bucket_name: str,
        object_name: str,
        data,
        length: int,
        content_type: str,
        auto_create_bucket: bool = True,
    ) -> None:
        """上传对象到 MinIO。"""
        if auto_create_bucket:
            MinioStorageService.ensure_bucket_exists(client=client, bucket_name=bucket_name)
        client.put_object(
            bucket_name=bucket_name,
            object_name=object_name,
            data=data,
            length=length,
            content_type=content_type,
        )

    @staticmethod
    def delete_object_by_storage_path(
        client: Minio, storage_path: str, ignore_not_found: bool = True
    ) -> bool:
        """
        通过 minio:// 路径删除对象。

        返回：
        - True: 删除成功或对象不存在(幂等成功)
        - False: 非 minio 路径（跳过）
        """
        if not MinioStorageService.is_minio_storage_path(storage_path):
            return False

        bucket_name, object_name = MinioStorageService.parse_storage_path(storage_path)
        try:
            client.remove_object(bucket_name=bucket_name, object_name=object_name)
            return True
        except S3Error as exc:
            if ignore_not_found and exc.code in {"NoSuchKey", "NoSuchObject"}:
                return True
            raise

    @staticmethod
    def delete_original_file(storage_path: str, client: Minio | None = None) -> bool:
        """
        按 storage_path 删除原文件，兼容 MinIO 对象与本地磁盘文件。

        - minio://... → 删除对象存储对象
        - uploads/... → 删除本地文件（文件不存在也视为幂等成功）
        - 其他格式   → 返回 False，交由调用方跳过
        """
        if MinioStorageService.is_minio_storage_path(storage_path):
            client = client or MinioStorageService.get_client()
            return MinioStorageService.delete_object_by_storage_path(
                client=client, storage_path=storage_path, ignore_not_found=True
            )

        if MinioStorageService.is_local_storage_path(storage_path):
            path = Path(storage_path)
            if ".." in path.parts:
                return False
            if path.is_file():
                path.unlink()
            return True

        return False
