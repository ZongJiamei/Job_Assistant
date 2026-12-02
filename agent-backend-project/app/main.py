from contextlib import asynccontextmanager
import threading
import time

from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app.core import register_exception_handlers
from app.core.logging_config import main_logger
from app.core.redis_client import RedisClient
from app.core.settings import settings
from app.db.database import SessionLocal, engine
from app.routes import auth_router, interview_router, learning_workflow_router, note_router, orchestrator_router, prompt_router, session_router, upload_router, user_router
from app.services.prompt_template_service import prompt_template_manager
from app.utils.intent_classifier import SemanticIntentClassifier

_ready_redis = RedisClient()
_last_ready_fail_log_at = 0.0
_READY_FAIL_LOG_INTERVAL_SECONDS = 30.0


@asynccontextmanager
async def lifespan(_: FastAPI):
    # 为简化流程，使用 create_all() 自动创建表
    # 注意：生产环境推荐使用 Alembic 进行数据库版本管理
    # Base.metadata.create_all(engine)

    # 预热 Redis：把生效中的提示词模板加载到缓存（Redis不可用时函数内部会自动跳过）
    db = SessionLocal()
    try:
        prompt_template_manager.load_all_effective_to_redis(db)
    finally:
        db.close()

    # 后台预热语义模型；避免模型下载或缓存异常阻塞应用启动。
    threading.Thread(
        target=SemanticIntentClassifier.get().warmup,
        name="semantic-intent-warmup",
        daemon=True,
    ).start()

    main_logger.info("应用启动完成，请通过此地址访问: http://127.0.0.1:8000")
    yield
    engine.dispose()

#在生产环境中，禁用 Swagger UI、Redoc 和 OpenAPI 规范文档
_is_prod = settings.app_env == "production"
app = FastAPI(
    title="User CRUD API",
    version="1.0.0",
    lifespan=lifespan,
    docs_url=None if _is_prod else "/docs",
    redoc_url=None if _is_prod else "/redoc",
    openapi_url=None if _is_prod else "/openapi.json",
)
register_exception_handlers(app)

# 挂载静态文件目录
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["Authorization", "Content-Type", "Accept"],
)

# 将用户相关接口统一挂载到 /users 前缀，便于路由分组与后续扩展版本。
app.include_router(user_router, prefix="/users", tags=["users"])
app.include_router(auth_router, prefix="/auth", tags=["auth"])
app.include_router(upload_router, tags=["upload"])
app.include_router(session_router, prefix="/sessions", tags=["sessions"])
app.include_router(interview_router, prefix="/interviews", tags=["interviews"])
app.include_router(learning_workflow_router,
                   prefix="/learning-workflows", tags=["learning_workflows"])
app.include_router(note_router, prefix="/notes", tags=["notes"])
app.include_router(orchestrator_router,
                   prefix="/agent/tasks", tags=["agent_tasks"])
app.include_router(prompt_router, prefix="/prompt", tags=["prompt_management"])


@app.get("/")
def root() -> dict[str, str]:
    # 入口信息接口：仅确认服务可访问。
    return {"message": "FastAPI user service is running"}


@app.get("/health/live", summary="服务存活检查", tags=["stability"])
def health_live() -> dict[str, str]:
    # liveness 仅检查服务进程是否正常对外响应，不探测任何外部依赖。
    return {"status": "healthy", "service": "running"}


def _probe_database() -> str:
    # readiness：仅执行 SELECT 1，确认 MySQL 可连通，不跑业务查询。
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return "connected"


def _probe_redis() -> str:
    # readiness：PING Redis；失败抛错，由上层统一记为 disconnected。
    if not _ready_redis.ping():
        raise RuntimeError("Redis PING 失败")
    return "connected"


@app.get("/health/ready", summary="服务就绪检查", tags=["stability"])
def health_ready():
    """校验 MySQL、Redis；任一异常返回 503。

    与 /health/live 区分：本接口探测外部依赖；任一失败则 status=unhealthy。
    Redis 不可用时业务可降级内存限流，但 ready 仍应返回 503。
    对象存储已迁移至阿里云 OSS（外部服务），不纳入就绪判定。
    """
    details: dict[str, object] = {"service": "running"}
    ok = True
    probes = {
        "database": _probe_database,
        "redis": _probe_redis,
    }
    for name, probe in probes.items():
        try:
            status_text = probe()
            details[name] = status_text
            # 非 connected（如半可用状态）也视为未就绪。
            if status_text != "connected":
                ok = False
        except Exception:
            details[name] = "disconnected"
            ok = False

    body = {"status": "healthy" if ok else "unhealthy", "details": details}
    if not ok:
        # 探活失败日志节流，避免编排器高频打点刷屏。
        global _last_ready_fail_log_at
        now = time.monotonic()
        if now - _last_ready_fail_log_at >= _READY_FAIL_LOG_INTERVAL_SECONDS:
            _last_ready_fail_log_at = now
            main_logger.error("就绪检查失败 details={}", details)
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=body,

        )
    return body
