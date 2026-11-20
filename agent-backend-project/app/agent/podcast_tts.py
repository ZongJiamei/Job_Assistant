"""火山播客 TTS 客户端：按话题生成双人播客，下载 MP3 字节，不落本地磁盘。"""

from __future__ import annotations

import asyncio
import json
import struct
import uuid

import httpx
import websockets

from app.core.logging_config import main_logger
from app.core.settings import settings

OUTPUT_FORMAT = "mp3"
WS_URL = "wss://openspeech.bytedance.com/api/v3/sami/podcasttts"
APP_KEY = "aGjiRDfUWi"
RESOURCE_ID = "volc.service_type.10050"
# action=4 prompt_text 硬上限 500；留余量
PROMPT_TEXT_MAX_CHARS = 480
SPEAKERS = (
    "zh_male_dayixiansheng_v2_saturn_bigtts",
    "zh_female_mizaitongxue_v2_saturn_bigtts",
)
NO_SESSION = {1, 2, 50, 51, 52}
WITH_CONNECT_ID = {50, 51, 52}


def generate_podcast_bytes(topic: str) -> tuple[bytes, str]:
    """同步入口：话题 → 播客 MP3 bytes。供现有同步 Service 调用。"""
    clean = topic.strip()
    if not clean:
        raise RuntimeError("播客话题为空")
    if len(clean) > PROMPT_TEXT_MAX_CHARS:
        main_logger.warning(
            "播客话题超长已截断 len={} -> {}",
            len(clean),
            PROMPT_TEXT_MAX_CHARS,
        )
        clean = clean[-PROMPT_TEXT_MAX_CHARS:]
    return asyncio.run(_podcast_to_bytes(clean))


def build_event_frame(event: int, payload: dict, session_id: str | None = None) -> bytes:
    """拼一帧客户端请求：4字节头 + event + [session_id] + JSON。整数一律大端。"""
    header = bytes([0x11, 0x14, 0x10, 0x00])
    body = struct.pack(">I", event)
    if event not in NO_SESSION:
        sid = (session_id or "").encode("utf-8")
        body += struct.pack(">I", len(sid)) + sid
    pay = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    return header + body + struct.pack(">I", len(pay)) + pay


def parse_frame(buf: bytes) -> tuple[int | None, dict]:
    """拆一帧服务端响应，返回 (event, json)。"""
    msg_type = (buf[1] >> 4) & 0xF
    p = 4
    event = None
    if buf[1] & 0b0100:
        event = struct.unpack(">I", buf[p:p + 4])[0]
        p += 4
        if event in WITH_CONNECT_ID:
            p += 4 + struct.unpack(">I", buf[p:p + 4])[0]
        elif event not in NO_SESSION:
            p += 4 + struct.unpack(">I", buf[p:p + 4])[0]

    if msg_type == 0b1111:
        err = struct.unpack(">I", buf[p:p + 4])[0]
        n = struct.unpack(">I", buf[p + 4:p + 8])[0]
        raise RuntimeError(
            f"播客服务端错误 {err}: {buf[p + 8:p + 8 + n].decode('utf-8', 'replace')}"
        )

    n = struct.unpack(">I", buf[p:p + 4])[0]
    raw = buf[p + 4:p + 4 + n]
    if ((buf[2] >> 4) & 0xF) == 1 and raw:
        try:
            return event, json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError:
            pass
    return event, {}


def _ws_connect(url: str, headers: dict):
    try:
        return websockets.connect(url, additional_headers=headers, max_size=2 ** 26)
    except TypeError:
        return websockets.connect(url, extra_headers=headers, max_size=2 ** 26)


async def _podcast_to_bytes(topic: str) -> tuple[bytes, str]:
    """连播客模型，收完整 MP3 临时链接后下载为 bytes。不保存对白脚本。"""
    if not settings.podcast_tts_app_id or not settings.podcast_tts_access_key:
        raise RuntimeError("未配置 PODCAST_TTS_APP_ID 或 PODCAST_TTS_ACCESS_KEY")

    session_id = uuid.uuid4().hex[:12]
    headers = {
        "X-Api-App-Id": settings.podcast_tts_app_id,
        "X-Api-Access-Key": settings.podcast_tts_access_key,
        "X-Api-Resource-Id": RESOURCE_ID,
        "X-Api-App-Key": APP_KEY,
        "X-Api-Request-Id": str(uuid.uuid4()),
    }
    payload = {
        "action": 4,
        "prompt_text": topic,
        "use_head_music": True,
        "use_tail_music": False,
        "audio_config": {"format": OUTPUT_FORMAT, "sample_rate": 24000, "speech_rate": 0},
        "input_info": {"return_audio_url": True},
        "speaker_info": {"random_order": False, "speakers": list(SPEAKERS)},
    }

    audio_url, err = None, None
    async with _ws_connect(WS_URL, headers) as ws:
        await ws.send(build_event_frame(1, {}))
        while True:
            try:
                chunk = await asyncio.wait_for(ws.recv(), timeout=180)
            except asyncio.TimeoutError:
                err = "等待播客服务端超时"
                break
            if isinstance(chunk, str):
                chunk = chunk.encode("latin1")
            ev, data = parse_frame(chunk)

            if ev == 50:
                await ws.send(build_event_frame(100, payload, session_id))
            elif ev == 150:
                await ws.send(build_event_frame(102, {}, session_id))
            elif ev == 363:
                audio_url = (data.get("meta_info") or {}).get("audio_url")
            elif ev == 152:
                if data.get("status_code") not in (None, 20000000):
                    err = json.dumps(data, ensure_ascii=False)
                break

        try:
            await ws.send(build_event_frame(2, {}))
        except Exception:
            pass

    if not audio_url:
        raise RuntimeError(f"没拿到播客 MP3 地址：{err or 'unknown'}")

    async with httpx.AsyncClient(timeout=120.0, follow_redirects=True) as http:
        download = await http.get(audio_url, headers={"User-Agent": "Mozilla/5.0"})
        download.raise_for_status()
        audio_bytes = download.content
    if not audio_bytes:
        raise RuntimeError("播客音频下载结果为空")
    return audio_bytes, OUTPUT_FORMAT
