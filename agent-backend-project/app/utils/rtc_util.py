"""火山 RTC 入房 Token：官方 AccessToken 算法，服务端用 AppKey 签发。"""

from __future__ import annotations

import base64
import hmac
import random
import struct
import time
from collections import OrderedDict
from hashlib import sha256

VERSION = "001"  # Token 明文版本前缀

# 官方权限位：发布流 0 会自动带上音/视/数据 1/2/3
PrivPublishStream = 0
privPublishAudioStream = 1
privPublishVideoStream = 2
privPublishDataStream = 3
PrivSubscribeStream = 4


def _pack_uint16(x: int) -> bytes:
    return struct.pack("<H", int(x))


def _pack_uint32(x: int) -> bytes:
    return struct.pack("<I", int(x))


def _pack_bytes(b: bytes) -> bytes:
    """uint16 长度 + 内容（小端）。"""
    return _pack_uint16(len(b)) + b


def _pack_string(string: str) -> bytes:
    return _pack_bytes(string.encode("utf-8"))


def _pack_map_uint32(m: dict[int, int]) -> bytes:
    """权限 map：条数(uint16) + 按 key 升序的 (uint16, uint32)；顺序参与签名。"""
    ordered = OrderedDict(sorted(m.items(), key=lambda item: int(item[0])))
    ret = _pack_uint16(len(ordered))
    for key, value in ordered.items():
        ret += _pack_uint16(key) + _pack_uint32(value)
    return ret


class AccessToken:
    """官方结构：二进制消息 + HMAC-SHA256(AppKey)。"""

    def __init__(self, app_id: str, app_key: str, room_id: str, user_id: str):
        self.app_id = app_id
        self.app_key = app_key
        self.room_id = room_id
        self.user_id = user_id
        self.issued_at = int(time.time())
        self.nonce = random.randint(1, 99999999)
        self.expire_at = 0
        self.privileges: dict[int, int] = {}

    def add_privilege(self, privilege: int, expire_ts: int) -> None:
        self.privileges[privilege] = expire_ts
        if privilege == PrivPublishStream:
            self.privileges[privPublishVideoStream] = expire_ts
            self.privileges[privPublishAudioStream] = expire_ts
            self.privileges[privPublishDataStream] = expire_ts

    def expire_time(self, expire_ts: int) -> None:
        self.expire_at = expire_ts

    def pack_msg(self) -> bytes:
        # 待签名字段顺序：nonce、issued_at、expire_at、room_id、user_id、privileges
        return (
            _pack_uint32(self.nonce)
            + _pack_uint32(self.issued_at)
            + _pack_uint32(self.expire_at)
            + _pack_string(self.room_id)
            + _pack_string(self.user_id)
            + _pack_map_uint32(self.privileges)
        )

    def serialize(self) -> str:
        message = self.pack_msg()
        signature = hmac.new(self.app_key.encode("utf-8"), message, sha256).digest()
        # 官方载荷是 pack(消息)+pack(签名)，不是裸拼 message+signature
        content = _pack_bytes(message) + _pack_bytes(signature)
        return VERSION + self.app_id + base64.b64encode(content).decode("utf-8")


class RTCUtil:
    """签发带发布+订阅权限的进房 Token。"""

    @staticmethod
    def generate_token(
        *,
        app_id: str,
        app_key: str,
        room_id: str,
        user_id: str,
        expire_seconds: int = 3600,
    ) -> str:
        expire_at = int(time.time()) + expire_seconds
        token = AccessToken(app_id, app_key, room_id, user_id)
        token.expire_time(expire_at)
        token.add_privilege(PrivSubscribeStream, expire_at)
        token.add_privilege(PrivPublishStream, expire_at)
        return token.serialize()
