"""Seedream 文生图客户端：生成图片并下载为字节，不落本地磁盘。"""

from __future__ import annotations

from pathlib import Path
from urllib.parse import urlparse

import httpx
from openai import OpenAI

from app.core.settings import settings

OUTPUT_FORMAT = "png"


def generate_image_bytes(prompt: str) -> tuple[bytes, str]:
    """调用 Seedream 出图，返回 (图片字节, 后缀)。"""
    if not settings.seedream_api_key:
        raise RuntimeError("未配置 SEEDREAM_API_KEY")

    client = OpenAI(
        base_url=settings.seedream_base_url,
        api_key=settings.seedream_api_key,
        timeout=120.0,
    )
    resp = client.images.generate(
        model=settings.seedream_model,
        prompt=prompt,
        size="2k",
        response_format="url",
        extra_body={
            "num_images": 1,
            "output_format": OUTPUT_FORMAT,
            "watermark": False,
        },
    )
    if not resp.data:
        raise RuntimeError("文生图未返回图片")

    image_url = resp.data[0].url
    if not image_url:
        raise RuntimeError("文生图未返回可下载地址")

    suffix = _guess_suffix(image_url)
    with httpx.Client(timeout=60.0, follow_redirects=True) as http:
        download = http.get(image_url, headers={"User-Agent": "Mozilla/5.0"})
        download.raise_for_status()
        image_bytes = download.content
    if not image_bytes:
        raise RuntimeError("文生图下载结果为空")
    return image_bytes, suffix


def _guess_suffix(url: str, fallback: str = OUTPUT_FORMAT) -> str:
    """从临时 URL 取后缀，没有则用 output_format。"""
    suffix = Path(urlparse(url).path).suffix.lower().lstrip(".")
    return suffix or fallback
