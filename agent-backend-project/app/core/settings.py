"""应用配置：从分层 .env 与操作系统环境变量加载，供全局单例 `settings` 使用。"""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from dotenv import dotenv_values


def _normalize_app_env(raw_env: str | None) -> str:
    """将原始 APP_ENV 归一为 `development` 或 `production`（prod/production 视为 production）。"""
    env = (raw_env or "").strip().lower()
    if env in {"prod", "production"}:
        return "production"
    return "development"


def _project_root() -> Path:
    """返回后端项目根目录（`app` 的上一级，用于定位 `.env.*` 文件）。"""
    return Path(__file__).resolve().parents[2]


def _load_layered_env() -> tuple[str, dict[str, Any]]:
    """
    读取 `项目根/.env.{app_env}` 并与 `os.environ` 合并（后者覆盖文件中的同名键）。

    返回: (标准化后的 app_env, 合并后的键值对)
    """
    app_env = _normalize_app_env(os.getenv("APP_ENV", "development"))
    root = _project_root()
    env_values = dotenv_values(root / f".env.{app_env}")
    merged = {**env_values, **os.environ}
    return app_env, merged


_DEV_CORS_ORIGINS = (
    "http://localhost:8080",
    "http://127.0.0.1:8080",
)


def _parse_cors_origins(raw: str, app_env: str) -> tuple[str, ...]:
    """解析 CORS_ORIGINS：逗号分隔；开发环境缺省回落到本地前端；生产必填且禁止 *。"""
    origins = tuple(item.strip() for item in raw.split(",") if item.strip())
    if not origins and app_env != "production":
        origins = _DEV_CORS_ORIGINS
    if app_env == "production" and not origins:
        raise RuntimeError("生产环境必须配置 CORS_ORIGINS")
    if "*" in origins:
        raise RuntimeError("启用凭证时不能使用 CORS 通配符 *")

    return origins


@dataclass(frozen=True)
class Settings:
    """
    不可变应用配置。通过 `from_env` 从环境构建；字段与 `.env` / 启动环境变量名对应见各字段注释。

    必填项在 `from_env` 内显式校验：MYSQL_URL、JWT_SECRET、MinIO 四元组、生产环境 CORS_ORIGINS 等。
    """

    app_env: str  # 运行环境：development / production
    cors_origins: tuple[str, ...]  # 允许跨域的前端 Origin 列表
    mysql_url: str  # SQLAlchemy 风格数据库连接串（如 mysql+pymysql://...）
    jwt_secret: str  # JWT 签名密钥
    jwt_algorithm: str  # JWT 算法，如 HS256
    jwt_access_expire_minutes: int  # Access Token 有效时长（分钟）
    jwt_refresh_expire_minutes: int  # Refresh Token 有效时长（分钟）
    minio_endpoint: str  # MinIO 服务地址（host:port，无协议）
    minio_access_key: str  # MinIO 访问 Key
    minio_secret_key: str  # MinIO 访问 Secret
    minio_bucket: str  # 默认存储桶名
    minio_secure: bool  # 是否对 MinIO 使用 HTTPS
    minio_public_endpoint: str  # MinIO 对外访问地址（如 https://xuemiantongai.top）；用于生成浏览器可访问的预签名 URL，留空则沿用内网地址
    minio_region: str  # 对象存储签名 Region：MinIO 用默认 us-east-1；阿里云 OSS 填地域 ID（如 cn-hongkong）
    deepseek_api_key: str  # 兼容 OpenAI 接口的 API Key（如 DeepSeek），流式聊天必填
    deepseek_base_url: str  # 兼容 OpenAI 的 API Base URL
    deepseek_model: str  # 模型名，如 deepseek-chat
    deepseek_temperature: float  # 采样温度
    deepseek_max_tokens: int  # 单次补全最大 token 数
    seedream_api_key: str  # 方舟 Seedream 文生图 API Key，调用时再校验
    seedream_base_url: str  # 方舟 OpenAI 兼容接口
    seedream_model: str  # 文生图模型名
    podcast_tts_app_id: str  # 火山语音播客 AppId（语音控制台，不是 RTC）
    podcast_tts_access_key: str  # 火山语音播客 Access Key
    dashscope_api_key: str  # DashScope API Key（Embedding 用，含密钥必须走环境变量）
    volc_access_key: str  # 火山引擎 Access Key（OCR 调用，扫描版 PDF 兜底）
    volc_secret_key: str  # 火山引擎 Secret Key
    volc_region: str  # 火山引擎服务地域（如 cn-north-1）
    rtc_app_id: str  # 火山 RTC AppId（不同环境可能不同）
    rtc_app_key: str  # 火山 RTC AppKey，用于服务端动态签发入房 Token
    rtc_token: str  # 本地手动调试用固定 RTC Token；生产环境使用 RTC_APP_KEY 动态签发
    rtc_token_expire_seconds: int  # 动态签发的 RTC Token 有效期（秒）
    rtc_room_id: str  # 手动 Token 调试时使用的固定 RTC 房间
    rtc_user_id: str  # 手动 Token 调试时使用的固定 RTC 用户
    rtc_model_name: str  # AI 语音面试使用的方舟模型名
    rtc_tts_voice: str  # AI 语音面试 TTS 音色
    rtc_tts_resource_id: str  # AI 语音面试 TTS ResourceId
    qdrant_host: str  # Qdrant 服务地址（不同环境会变）
    qdrant_port: int  # Qdrant 服务端口（不同环境会变）
    redis_host: str  # Redis 服务器地址
    redis_port: int  # Redis 服务器端口
    redis_db: int  # Redis 数据库编号
    redis_password: str  # Redis 密码
    working_memory_ttl_seconds: int  # 工作记忆 Redis TTL 秒数，默认 3 天
    instant_memory_max_chars: int  # 短期记忆注入 Prompt 前的字符预算上限

    @staticmethod
    def from_env() -> "Settings":
        """
        从分层 env 与 `os.environ` 解析出 `Settings` 实例；缺必填项时抛出 `RuntimeError`。
        大模型相关项允许为空 Key（调用模型时再失败），与 MinIO/JWT/DB 策略不同处见代码分支。
        """
        app_env, values = _load_layered_env()

        mysql_url = str(values.get("MYSQL_URL", "")).strip()
        if not mysql_url:
            raise RuntimeError("缺少必填环境变量 MYSQL_URL")

        jwt_secret = str(values.get("JWT_SECRET", "")).strip()
        if not jwt_secret:
            raise RuntimeError("缺少必填环境变量 JWT_SECRET")

        cors_origins = _parse_cors_origins(
            str(values.get("CORS_ORIGINS", "")).strip(),
            app_env,
        )

        minio_endpoint = str(values.get(
            "MINIO_ENDPOINT", "127.0.0.1:9000")).strip()
        minio_access_key = str(values.get(
            "MINIO_ACCESS_KEY", "minioadmin")).strip()
        minio_secret_key = str(values.get(
            "MINIO_SECRET_KEY", "minioadmin")).strip()
        minio_bucket = str(values.get("MINIO_BUCKET", "ai-resources")).strip()
        if not minio_endpoint or not minio_access_key or not minio_secret_key or not minio_bucket:
            raise RuntimeError("MinIO config is incomplete")
        minio_region = str(values.get("MINIO_REGION", "us-east-1")).strip()

        deepseek_api_key = str(values.get("DEEPSEEK_API_KEY", "")).strip()
        deepseek_base_url = str(values.get(
            "DEEPSEEK_BASE_URL", "https://api.deepseek.com")).strip()
        deepseek_model = str(values.get(
            "DEEPSEEK_MODEL", "deepseek-chat")).strip()
        deepseek_temperature = float(values.get("DEEPSEEK_TEMPERATURE", 0.7))
        deepseek_max_tokens = int(values.get("DEEPSEEK_MAX_TOKENS", 1024))
        seedream_api_key = str(values.get("SEEDREAM_API_KEY", "")).strip()
        seedream_base_url = str(
            values.get("SEEDREAM_BASE_URL",
                       "https://ark.cn-beijing.volces.com/api/v3")
        ).strip()
        seedream_model = str(values.get(
            "SEEDREAM_MODEL", "doubao-seedream-5-0-260128")).strip()
        podcast_tts_app_id = str(values.get("PODCAST_TTS_APP_ID", "")).strip()
        podcast_tts_access_key = str(
            values.get("PODCAST_TTS_ACCESS_KEY", "")).strip()

        dashscope_api_key = str(values.get("DASHSCOPE_API_KEY", "")).strip()

        # 火山 OCR 凭证：缺省时不强制报错，调到 OCR 时再失败（与 DashScope 策略保持一致）
        volc_access_key = str(values.get("VOLC_ACCESS_KEY", "")).strip()
        volc_secret_key = str(values.get("VOLC_SECRET_KEY", "")).strip()
        volc_region = str(values.get("VOLC_REGION", "cn-north-1")).strip()

        rtc_app_id = str(values.get(
            "RTC_APP_ID", "6a842a1e58b506019ba74f1d")).strip()
        rtc_app_key = str(values.get("RTC_APP_KEY", "")).strip()
        rtc_token = str(values.get("RTC_TOKEN", "")).strip()
        rtc_token_expire_seconds = int(
            values.get("RTC_TOKEN_EXPIRE_SECONDS", 7200))
        rtc_room_id = str(values.get("RTC_ROOM_ID", "room_demo_001")).strip()
        rtc_user_id = str(values.get("RTC_USER_ID", "user_web")).strip()
        rtc_model_name = str(values.get(
            "RTC_MODEL_NAME", "doubao-seed-2-0-lite-260428")).strip()
        rtc_tts_voice = str(values.get(
            "RTC_TTS_VOICE", "zh_female_wanwanxiaohe_moon_bigtts")).strip()
        rtc_tts_resource_id = str(values.get(
            "RTC_TTS_RESOURCE_ID", "seed-tts-1.0")).strip()

        qdrant_host = str(values.get("QDRANT_HOST", "localhost")).strip()
        qdrant_port = int(values.get("QDRANT_PORT", 6333))

        return Settings(
            app_env=app_env,
            cors_origins=cors_origins,
            mysql_url=mysql_url,
            jwt_secret=jwt_secret,
            jwt_algorithm=str(values.get("JWT_ALGORITHM", "HS256")),
            jwt_access_expire_minutes=int(
                values.get("JWT_ACCESS_EXPIRE_MINUTES", 30)),
            jwt_refresh_expire_minutes=int(values.get(
                "JWT_REFRESH_EXPIRE_MINUTES", 10080)),
            minio_endpoint=minio_endpoint,
            minio_access_key=minio_access_key,
            minio_secret_key=minio_secret_key,
            minio_bucket=minio_bucket,
            minio_secure=str(values.get("MINIO_SECURE", "false")
                             ).strip().lower() == "true",
            minio_public_endpoint=str(
                values.get("MINIO_PUBLIC_ENDPOINT", "")).strip(),
            minio_region=minio_region,
            deepseek_api_key=deepseek_api_key,
            deepseek_base_url=deepseek_base_url,
            deepseek_model=deepseek_model,
            deepseek_temperature=deepseek_temperature,
            deepseek_max_tokens=deepseek_max_tokens,
            seedream_api_key=seedream_api_key,
            seedream_base_url=seedream_base_url,
            seedream_model=seedream_model,
            podcast_tts_app_id=podcast_tts_app_id,
            podcast_tts_access_key=podcast_tts_access_key,
            dashscope_api_key=dashscope_api_key,
            volc_access_key=volc_access_key,
            volc_secret_key=volc_secret_key,
            volc_region=volc_region,
            rtc_app_id=rtc_app_id,
            rtc_app_key=rtc_app_key,
            rtc_token=rtc_token,
            rtc_token_expire_seconds=rtc_token_expire_seconds,
            rtc_room_id=rtc_room_id,
            rtc_user_id=rtc_user_id,
            rtc_model_name=rtc_model_name,
            rtc_tts_voice=rtc_tts_voice,
            rtc_tts_resource_id=rtc_tts_resource_id,
            qdrant_host=qdrant_host,
            qdrant_port=qdrant_port,
            redis_host=str(values.get("REDIS_HOST", "127.0.0.1")).strip(),
            redis_port=int(values.get("REDIS_PORT", 6379)),
            redis_db=int(values.get("REDIS_DB", 0)),
            redis_password=str(values.get("REDIS_PASSWORD", "")).strip(),
            working_memory_ttl_seconds=int(values.get(
                "WORKING_MEMORY_TTL_SECONDS", 259200)),
            instant_memory_max_chars=int(values.get(
                "INSTANT_MEMORY_MAX_CHARS", 12000)),
        )


# 进程级单例：import 时即按当前 APP_ENV 加载
settings = Settings.from_env()
