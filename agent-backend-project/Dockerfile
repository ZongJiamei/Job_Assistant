# 后端生产镜像：FastAPI + Uvicorn（ASGI）
# 直接用 uvicorn 启动。
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# 少数依赖可能需要从源码编译，装 gcc 兜底；PyMySQL 为纯 Python，无需 MySQL 客户端库
RUN apt-get update \
    && apt-get install -y --no-install-recommends gcc \
    && rm -rf /var/lib/apt/lists/*

# 先装依赖，利用镜像层缓存
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# 预创建需要持久化的目录，并以非 root 用户运行。
# 使用命名卷（named volume）时，Docker 会沿用镜像内目录的属主，
# 从而避免非 root 用户写入卷目录时权限不足。#用户上传文件夹
RUN mkdir -p /app/uploads /app/data/fastembed_cache \
    && useradd -m appuser \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

# 注意：LangGraph 工作流检查点使用进程内 MemorySaver，
# 多 worker 会因请求轮询导致工作流状态丢失，故固定 --workers 1。
# 如需提升并发，请先将 checkpointer 外部化（Redis/Postgres）后再调大。
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
