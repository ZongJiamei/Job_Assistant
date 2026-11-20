import threading
import time

from fastapi import Request
from redis.exceptions import RedisError

from app.core import raise_error
from app.core.logging_config import main_logger
from app.core.redis_client import RedisClient
from app.core.settings import settings
from app.security import decode_token

# 全局锁：保证降级到内存时并发请求下计数更新的原子性
_LOCK = threading.Lock()
# 计数存储：key -> (窗口起点, 已请求次数)
_WINDOWS: dict[str, tuple[int, int]] = {}
_redis_client = RedisClient()
_last_degraded_log_at = 0.0
_DEGRADED_LOG_INTERVAL_SECONDS = 30.0


def get_real_ip(request: Request) -> str:
    """从 X-Forwarded-For 右侧取客户端 IP，无 XFF 时回退直连 IP。"""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        parts = [part.strip() for part in forwarded.split(",") if part.strip()]
        # nginx 用 $proxy_add_x_forwarded_for 把 $remote_addr 追加到末尾；
        # 左侧可能来自客户端伪造，故只信任最右侧这一段。
        if parts:
            return parts[-1]
    return request.client.host if request.client else "unknown"


def _try_user_id(request: Request) -> str | None:
    """从 Bearer access token 取 user_id，不查库；无效 token 则回退 IP。"""
    authorization = request.headers.get("authorization") or ""
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        return None
    try:
        payload = decode_token(
            token.strip(),
            secret=settings.jwt_secret,
            algorithm=settings.jwt_algorithm,
        )
    except Exception:
        return None
    if payload.get("typ") != "access":
        return None
    user_id = payload.get("sub")
    return str(user_id) if user_id else None


def _memory_incr(key: str, window_seconds: int) -> int:
    """进程内固定窗口递增，返回本次计数。"""
    now = int(time.time())
    window_start = now - (now % window_seconds)
    with _LOCK:
        last_start, count = _WINDOWS.get(key, (window_start, 0))
        if last_start != window_start:
            last_start, count = window_start, 0
        count += 1
        _WINDOWS[key] = (last_start, count)
        return count


def _warn_degraded(exc: Exception) -> None:
    """Redis 不可用时降级告警，避免每个请求都打日志。"""
    global _last_degraded_log_at
    now = time.monotonic()
    if now - _last_degraded_log_at < _DEGRADED_LOG_INTERVAL_SECONDS:
        return
    _last_degraded_log_at = now
    main_logger.warning("Redis 限流不可用，已降级为进程内存限流：{}", exc)


def rate_limit_dep(limit: int, window_seconds: int, key_prefix: str):
    """Redis 固定窗口限流；登录用户按 user_id，未登录按真实 IP。Redis 故障降级内存。"""

    async def dependency(request: Request) -> None:
        user_id = _try_user_id(request)
        identity = f"user:{user_id}" if user_id else get_real_ip(request)
        key = f"ratelimit:{key_prefix}:{identity}"
        try:
            count = _redis_client.incr_with_ttl(key, window_seconds)
        except RedisError as exc:
            _warn_degraded(exc)
            count = _memory_incr(key, window_seconds)
        if count > limit:
            main_logger.warning(
                "用户触发接口限流 identity={} scene={}",
                identity,
                key_prefix,
            )
            raise_error(
                code=429,
                message="请求过于频繁，请稍后再试",
                detail={"limit": limit, "window_seconds": window_seconds},
            )

    return dependency
