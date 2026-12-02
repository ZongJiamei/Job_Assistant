"""硅基流动 Kolors 文生图客户端：沿用 SEEDREAM_* 配置，返回 PNG 字节。"""

from __future__ import annotations

from io import BytesIO

import httpx
from PIL import Image, UnidentifiedImageError

from app.core.settings import settings

OUTPUT_FORMAT = "png"


def generate_image_bytes(prompt: str) -> tuple[bytes, str]:
    """调用硅基流动出图，返回 (PNG 图片字节, 后缀)，不落本地磁盘。"""
    if not settings.seedream_api_key:
        raise RuntimeError("未配置 SEEDREAM_API_KEY")

    base_url = settings.seedream_base_url.rstrip("/")
    endpoint = (
        base_url if base_url.endswith("/images/generations")
        else f"{base_url}/images/generations"
    )
    payload = {
        "model": settings.seedream_model,
        "prompt": prompt,
        "image_size": "1024x1024",
        "num_inference_steps": 20,
        "guidance_scale": 7.5,
    }
    with httpx.Client(timeout=120.0, follow_redirects=True) as http:
        response = http.post(
            endpoint,
            headers={"Authorization": f"Bearer {settings.seedream_api_key}"},
            json=payload,
        )
        if response.is_error:
            try:
                error = response.json()
                detail = (
                    error.get("message") or error.get("error")
                    if isinstance(error, dict) else error
                )
            except ValueError:
                detail = response.text[:500]
            raise RuntimeError(
                f"硅基流动文生图请求失败（HTTP {response.status_code}）: "
                f"{detail or response.reason_phrase}"
            )
        response.raise_for_status()
        try:
            result = response.json()
        except ValueError as exc:
            raise RuntimeError("文生图接口返回了非 JSON 数据") from exc
        if not isinstance(result, dict):
            raise RuntimeError("文生图响应格式不正确")

        images = result.get("images")
        if not isinstance(images, list) or not images:
            raise RuntimeError(str(result.get("message") or "文生图未返回图片"))
        image_url = images[0].get("url") if isinstance(images[0], dict) else None
        if not isinstance(image_url, str) or not image_url.strip():
            raise RuntimeError("文生图未返回可下载地址")

        # 鉴权仅传给生成接口，避免把 API Key 带到图片下载域名。
        download = http.get(
            image_url, headers={"User-Agent": "Mozilla/5.0"}, timeout=60.0
        )
        download.raise_for_status()
        image_bytes = download.content
    if not image_bytes:
        raise RuntimeError("文生图下载结果为空")

    # 调用方固定以 .png 和 image/png 存储，统一转换服务端返回的图片格式。
    try:
        with Image.open(BytesIO(image_bytes)) as image:
            output = BytesIO()
            image.convert("RGBA").save(output, format=OUTPUT_FORMAT.upper())
    except (UnidentifiedImageError, OSError) as exc:
        raise RuntimeError("文生图下载内容不是有效图片") from exc
    return output.getvalue(), OUTPUT_FORMAT
