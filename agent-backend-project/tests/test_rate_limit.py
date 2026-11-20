import sys
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from redis.exceptions import RedisError
from starlette.requests import Request

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.core import register_exception_handlers
from app.core.rate_limit import get_real_ip, rate_limit_dep
from app.core.redis_client import RedisClient, _INCR_EXPIRE_LUA
from app.core.settings import settings
from app.security import create_access_token


def _make_request(
    *,
    client_ip: str = "127.0.0.1",
    xff: str | None = None,
    authorization: str | None = None,
) -> Request:
    headers: list[tuple[bytes, bytes]] = []
    if xff is not None:
        headers.append((b"x-forwarded-for", xff.encode("latin-1")))
    if authorization is not None:
        headers.append((b"authorization", authorization.encode("latin-1")))
    return Request(
        {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": "GET",
            "scheme": "http",
            "path": "/",
            "raw_path": b"/",
            "query_string": b"",
            "headers": headers,
            "client": (client_ip, 12345),
            "server": ("test", 80),
        }
    )


def _build_limited_app(limit: int, prefix: str) -> FastAPI:
    app = FastAPI()
    register_exception_handlers(app)
    limiter = rate_limit_dep(limit=limit, window_seconds=60, key_prefix=prefix)

    @app.get("/hit", dependencies=[Depends(limiter)])
    def hit() -> dict[str, bool]:
        return {"ok": True}

    return app


@pytest.fixture(autouse=True)
def _reset_rate_limit_state():
    from app.core import rate_limit as rl

    rl._WINDOWS.clear()
    rl._last_degraded_log_at = 0.0
    yield
    rl._WINDOWS.clear()


@pytest.fixture
def fake_redis(monkeypatch):
    store: dict[str, int] = {}

    def incr_with_ttl(key: str, ttl: int) -> int:
        store[key] = store.get(key, 0) + 1
        return store[key]

    monkeypatch.setattr("app.core.rate_limit._redis_client.incr_with_ttl", incr_with_ttl)
    return store


def test_get_real_ip_uses_rightmost_xff() -> None:
    # nginx 会把真实来源 IP 追加到 XFF 末尾，故取最右侧那一跳。
    request = _make_request(client_ip="172.18.0.5", xff="1.1.1.1, 2.2.2.2, 9.9.9.9")
    assert get_real_ip(request) == "9.9.9.9"


def test_get_real_ip_falls_back_to_client_without_xff() -> None:
    # 无 XFF（如本地直连）时回退直连 IP。
    request = _make_request(client_ip="9.9.9.9", xff=None)
    assert get_real_ip(request) == "9.9.9.9"


def test_incr_with_ttl_uses_lua_eval() -> None:
    client = RedisClient.__new__(RedisClient)
    captured: dict[str, object] = {}

    class _FakeRedis:
        def eval(self, script: str, num_keys: int, key: str, ttl: int) -> int:
            captured["script"] = script
            captured["num_keys"] = num_keys
            captured["key"] = key
            captured["ttl"] = ttl
            return 1

    client.client = _FakeRedis()
    assert client.incr_with_ttl("ratelimit:demo:127.0.0.1", 60) == 1
    assert captured["script"] == _INCR_EXPIRE_LUA
    assert captured["num_keys"] == 1
    assert captured["ttl"] == 60


def test_redis_ping_uses_client_ping() -> None:
    client = RedisClient.__new__(RedisClient)

    class _FakeRedis:
        def ping(self) -> bool:
            return True

    client.client = _FakeRedis()
    assert client.ping() is True


def test_rate_limit_returns_429_after_threshold(fake_redis) -> None:
    prefix = f"ut_{uuid4().hex[:8]}"
    client = TestClient(_build_limited_app(limit=2, prefix=prefix))

    assert client.get("/hit").status_code == 200
    assert client.get("/hit").status_code == 200
    blocked = client.get("/hit")
    assert blocked.status_code == 429
    assert blocked.json()["message"] == "请求过于频繁，请稍后再试"


def test_spoofed_xff_cannot_bypass_rate_limit(fake_redis) -> None:
    prefix = f"ut_{uuid4().hex[:8]}"
    client = TestClient(_build_limited_app(limit=2, prefix=prefix))

    # 客户端伪造最左侧，nginx 把真实 IP(9.9.9.9) 追加到最右侧。
    assert client.get("/hit", headers={"X-Forwarded-For": "1.1.1.1, 9.9.9.9"}).status_code == 200
    assert client.get("/hit", headers={"X-Forwarded-For": "2.2.2.2, 9.9.9.9"}).status_code == 200
    # 同一真实 IP 第 3 次被限，说明换左侧伪造无效。
    spoofed = client.get("/hit", headers={"X-Forwarded-For": "8.8.8.8, 9.9.9.9"})
    assert spoofed.status_code == 429


def test_redis_failure_falls_back_to_memory_without_500(monkeypatch) -> None:
    def boom(key: str, ttl: int) -> int:
        raise RedisError("redis down")

    monkeypatch.setattr("app.core.rate_limit._redis_client.incr_with_ttl", boom)
    prefix = f"ut_{uuid4().hex[:8]}"
    client = TestClient(_build_limited_app(limit=2, prefix=prefix))

    assert client.get("/hit").status_code == 200
    assert client.get("/hit").status_code == 200
    blocked = client.get("/hit")
    assert blocked.status_code == 429
    assert blocked.status_code != 500


def test_logged_in_user_is_limited_by_user_id(fake_redis) -> None:
    prefix = f"ut_{uuid4().hex[:8]}"
    token = create_access_token(
        user_id=42,
        secret=settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
        expires_minutes=30,
    )
    client = TestClient(_build_limited_app(limit=1, prefix=prefix))
    headers = {"Authorization": f"Bearer {token}"}

    assert client.get("/hit", headers=headers).status_code == 200
    assert client.get("/hit", headers=headers).status_code == 429
    # 未登录走 IP 维度，不应被同一用户桶拦住。
    assert client.get("/hit").status_code == 200
    assert fake_redis[f"ratelimit:{prefix}:user:42"] == 2
