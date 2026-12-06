# Job Assistant多智能体求职训练平台

基于 **FastAPI、Vue 3、LangChain 和 LangGraph** 构建的前后端分离项目，面向求职备考提供资料问答、学习测评、语音模拟面试、知识卡、播客和笔记管理功能。

项目覆盖从资料导入、知识检索、交互训练到结果归档的应用链路，适合用于学习 AI 应用开发、工作流编排和服务部署。

> 仓库不提供真实密钥、环境变量文件、服务器证书、Nginx 配置及 Docker Compose 部署配置。克隆后需要自行准备运行环境。本文中的配置值均为占位示例，不能直接用于生产。

## 功能概览

- **资料与知识库**：上传 PDF、Word 等资料，进行文本提取、扫描版 PDF OCR 兜底、文本清洗和递归切分，支持按用户隔离的向量检索与引用来源展示。
- **学习测评**：生成单选、多选和简答题，等待用户提交答案后评分，输出薄弱点、点评和复盘内容。
- **流程总控**：统一接收聊天请求，根据用户选定的智能体与语义意图决定启动工作流或返回普通流式回答。
- **语音模拟面试**：从用户输入或最新简历准备候选人背景，经确认后启动 RTC 语音面试，展示实时字幕，结束时保存问答和时长。
- **知识卡与播客**：整理知识点，调用硅基流动 Kolors 生成图片，调用火山语音服务生成双人播客，并将附件保存到对象存储。
- **分层记忆**：结合 MySQL 会话历史、Redis 工作记忆与滚动摘要、MySQL 用户长期画像，组织个性化上下文。
- **笔记管理**：支持笔记创建、查询、修改和删除，以及评分后的笔记归档接力。
- **提示词管理**：支持提示词模板读取、版本管理、回滚和 Redis 缓存。
- **基础治理**：JWT 鉴权、用户数据隔离、Redis 共享限流、异常处理、日志轮转和分层健康检查。

## 界面预览

**学习测评 · 出题**：在学习室中生成单选、多选和简答题，等待用户作答。

![学习测评出题](docs/images/quiz-generate.png)

**学习测评 · 评分**：提交答案后输出得分、逐题点评与参考要点，并给出整体评价和薄弱点。

![学习测评评分结果](docs/images/quiz-result.png)

**语音模拟面试**：确认候选人背景后启动 RTC 语音面试，实时展示 AI 提问与字幕。

![语音模拟面试](docs/images/voice-interview.png)

**测评笔记归档**：评分结果通过 A2A 接力生成测评概览笔记，可在笔记本中继续编辑。

![测评笔记归档](docs/images/note-archive.png)

## 技术组成

**后端**：Python 3.12、FastAPI、Pydantic、SQLAlchemy、Alembic、Uvicorn。

**前端**：Vue 3、TypeScript、Vite、Element Plus、Pinia、Vue Router、火山引擎 RTC Web SDK。

**AI 与工作流**：LangChain、LangGraph、FastEmbed、BGE 中文语义向量模型、DeepSeek、DashScope Embedding、硅基流动 Kolors、火山 OCR／语音服务。

**数据与基础设施**：MySQL、Redis、Qdrant、MinIO／兼容 S3 的对象存储、Docker、Nginx。

各组件承担的职责：

- **MySQL**：用户、会话、消息、资源元数据、知识切片原文、工作流状态、用户画像和笔记。
- **Redis**：近期对话、摘要、提示词缓存及跨后端实例共享的限流计数。
- **Qdrant**：资料切片向量及带用户条件过滤的相似度检索。
- **对象存储**：上传文件、图片、播客音频等二进制资源；数据库保存资源引用。

## 目录结构

```text
Job_Assistant/
├── agent-backend-project/
│   ├── app/
│   │   ├── agent/          # 模型客户端、提示词、A2A 消息和工作流节点
│   │   ├── core/           # 配置、日志、鉴权相关支持、Redis 和限流
│   │   ├── db/             # 数据模型与数据库连接
│   │   ├── rag/            # 文档解析、OCR、切片、向量化与检索
│   │   ├── routes/         # HTTP 接口
│   │   ├── schemas/        # 请求与响应模型
│   │   ├── services/       # 业务服务、记忆与任务编排
│   │   └── utils/          # 语义分类等工具
│   ├── alembic/            # 数据库迁移
│   ├── scripts/            # 示例数据、过期资源清理等脚本
│   ├── tests/
│   ├── alembic.ini
│   ├── Dockerfile
│   └── requirements.txt
├── agent-frontend-project/
│   ├── src/
│   │   ├── api/            # HTTP、SSE 与令牌处理
│   │   ├── components/     # 聊天气泡、测评、知识卡等组件
│   │   ├── composables/    # 会话发送等复用逻辑
│   │   ├── router/
│   │   ├── utils/          # 字幕解析、Markdown 等工具
│   │   └── views/          # 登录、学习室、面试间、语音面试与笔记
│   ├── package.json
│   └── vite.config.ts
├── docs/
│   └── images/         # README 界面截图
└── README.md
```

## 核心流程

### 总控与意图识别

前端统一调用 `POST /agent/tasks/start`。总控先读取用户选择的智能体，再使用语义相似度确认是否触发该工作流。匹配不足或分类不可用时回退普通聊天。

当前实现只确认所选工作流的意图，不会在所有智能体之间自动选路。分类工具使用 FastEmbed 加载 `BAAI/bge-small-zh-v1.5`，总控阈值为 `0.58`；该分数是相似度，不是概率。

### 学习测评与接力

学习测评通过 LangGraph 组织出题、等待作答、评分与结果汇总，使用 `run_id` 关联业务记录，并通过 `interrupt` 和恢复调用衔接用户提交。

A2A 接力采用项目内的消息信封、目标白名单与处理器注册机制。当前已注册笔记归档处理器；白名单允许的其他目标不代表都已有可执行处理器。本实现不等同于完整的标准 A2A 协议服务。

### RAG 与记忆

资料解析后，原文切片进入 MySQL，向量进入 Qdrant。当前 Embedding 使用 DashScope `text-embedding-v4`，向量维度为 `1024`；更换模型或维度时需要同步处理已有向量集合。

用户档案保存岗位、经验、技能、薄弱点和学习偏好等信息。普通聊天成功结束后，可按写入意图异步抽取并更新画像；读取时按问题选择相关字段注入上下文。当前自动更新入口主要来自用户聊天，不应将简历或测评结果自动写入画像视为已接通的能力。

## 本地运行

### 1. 准备依赖服务

准备 Python 3.12、兼容 Vite 7 的 Node.js 和 npm，以及下列可访问服务：

- MySQL 8：提前创建数据库及具有迁移权限的账号。
- Redis 7。
- Qdrant：默认 HTTP 端口为 `6333`。
- MinIO 或兼容 S3 的对象存储：准备账号及桶访问权限。

服务可通过自行编写的 Compose 文件启动，也可以使用已有实例。本地连接使用宿主机地址，容器内连接使用对应服务名；二者不要混用。

克隆代码：

```bash
git clone https://github.com/ZongJiamei/Job_Assistant.git
cd Job_Assistant
```

### 2. 安装后端依赖

```bash
cd agent-backend-project
python -m venv .venv
```

Windows PowerShell 激活：

```powershell
.\.venv\Scripts\Activate.ps1
```

Linux／macOS 激活：

```bash
source .venv/bin/activate
```

安装依赖：

```bash
python -m pip install -r requirements.txt
```

### 3. 创建后端环境文件

在 `agent-backend-project` 中自行创建 `.env.development`：

```dotenv
APP_ENV=development
CORS_ORIGINS=http://localhost:8080,http://127.0.0.1:8080

MYSQL_URL=mysql+pymysql://appuser:REPLACE_DB_PASSWORD@127.0.0.1:3306/agent_project_database?charset=utf8mb4
JWT_SECRET=REPLACE_WITH_RANDOM_SECRET
JWT_ALGORITHM=HS256
JWT_ACCESS_EXPIRE_MINUTES=120
JWT_REFRESH_EXPIRE_MINUTES=10080

REDIS_HOST=127.0.0.1
REDIS_PORT=6379
REDIS_DB=0
REDIS_PASSWORD=

QDRANT_HOST=127.0.0.1
QDRANT_PORT=6333

MINIO_ENDPOINT=127.0.0.1:9000
MINIO_ACCESS_KEY=REPLACE_STORAGE_ACCESS_KEY
MINIO_SECRET_KEY=REPLACE_STORAGE_SECRET_KEY
MINIO_BUCKET=ai-resources
MINIO_SECURE=false
MINIO_REGION=us-east-1
MINIO_PUBLIC_ENDPOINT=

DEEPSEEK_API_KEY=REPLACE_DEEPSEEK_API_KEY
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat
DASHSCOPE_API_KEY=REPLACE_DASHSCOPE_API_KEY
```

将所有 `REPLACE_*` 替换为自己的值。MySQL 密码若含特殊字符，需要进行连接串 URL 编码。

配置读取规则：

1. 先从进程环境变量读取 `APP_ENV`，默认是 `development`。
2. 加载后端根目录的 `.env.{APP_ENV}`。
3. 操作系统环境变量覆盖文件中的同名配置。

因此，切换生产环境时需要在启动进程或容器环境中设置 `APP_ENV=production`。每个变量只保留一份，避免重复定义覆盖有效配置。

### 4. 配置可选模型能力

需要知识卡、播客、OCR 或语音面试时，在环境文件中补充相应凭证：

```dotenv
# 知识卡：客户端已适配硅基流动 Kolors，沿用原有变量名。
SEEDREAM_API_KEY=REPLACE_SILICONFLOW_API_KEY
SEEDREAM_BASE_URL=https://api.siliconflow.cn/v1
SEEDREAM_MODEL=Kwai-Kolors/Kolors

# 扫描版 PDF OCR，以及 RTC OpenAPI 请求使用的火山凭证。
VOLC_ACCESS_KEY=REPLACE_VOLC_ACCESS_KEY
VOLC_SECRET_KEY=REPLACE_VOLC_SECRET_KEY
VOLC_REGION=cn-north-1

# RTC：使用自己的应用 ID、应用密钥和已开通的模型配置。
RTC_APP_ID=REPLACE_RTC_APP_ID
RTC_APP_KEY=REPLACE_RTC_APP_KEY
RTC_TOKEN_EXPIRE_SECONDS=7200
RTC_MODEL_NAME=REPLACE_AVAILABLE_RTC_MODEL
RTC_TTS_VOICE=REPLACE_AVAILABLE_VOICE
RTC_TTS_RESOURCE_ID=REPLACE_TTS_RESOURCE_ID

# 播客：当前客户端使用旧版语音 App ID + Access Token 鉴权。
PODCAST_TTS_APP_ID=REPLACE_SPEECH_APP_ID
PODCAST_TTS_ACCESS_KEY=REPLACE_SPEECH_ACCESS_TOKEN
```

RTC 配置 `RTC_APP_KEY` 后，由后端动态生成入房 Token。固定 Token 调试方式需要额外配置 `RTC_TOKEN`、`RTC_ROOM_ID` 和 `RTC_USER_ID`，并确保三者匹配。

播客配置项中的 `ACCESS_KEY` 对应旧版语音应用的 **Access Token**；新版控制台生成的 API Key 不能直接替换，需先适配客户端鉴权。模型可用性、调用权限、免费额度与计费以各服务平台为准。

### 5. 迁移数据库并启动后端

在后端目录执行：

```bash
alembic upgrade head
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

先迁移、后启动。当前启动代码没有自动执行 `create_all()`，旧版后端说明中有关自动建表的描述不适用于当前实现。

开发环境可访问：

- API 文档：`http://127.0.0.1:8000/docs`
- 存活检查：`http://127.0.0.1:8000/health/live`
- 就绪检查：`http://127.0.0.1:8000/health/ready`

首次意图分类模型加载可能需要下载模型文件，缓存位于后端 `data/fastembed_cache`。网络受限时需提前准备可用的模型缓存或下载环境。

### 6. 启动前端

在 `agent-frontend-project` 中创建 `.env.development`：

```dotenv
VITE_API_BASE_URL=/api
VITE_API_PROXY_TARGET=http://127.0.0.1:8000
```

另开终端，在前端目录执行：

```bash
npm ci
npm run dev
```

访问 `http://localhost:8080`，通过登录页注册并登录。开发服务器将 `/api` 请求代理到后端，并移除 `/api` 前缀。

## 主要接口与页面

后端直接访问时不带 `/api`；通过前端开发代理或生产 Nginx 访问时，通常使用 `/api` 前缀。

- `POST /auth/register`、`POST /auth/login`、`POST /auth/refresh`：用户认证。
- `/sessions`：会话与历史消息。
- `POST /agent/tasks/start`：总控入口，按分支返回 SSE 或工作流 JSON。
- `POST /upload/file`：资源上传与文档摄入。
- `GET /learning-workflows/{run_id}`：查询学习工作流状态。
- `POST /learning-workflows/{run_id}/submit`：提交测评答案。
- `POST /interviews/confirm`：确认背景并启动语音面试。
- `POST /interviews/{interview_id}/voice/finish`：结束语音面试并保存记录。
- `/notes`：笔记 CRUD。
- `/prompt`：提示词相关接口。

前端主要页面为 `/study-room`、`/interview-room`、`/voice-interview` 和 `/notebook`，未登录时由路由守卫跳转登录页。

## 生产部署

生产环境建议使用 Docker 构建后端，Nginx 托管前端并代理 API；数据库、缓存和向量库在内部网络通信。

由于服务器配置不纳入仓库，需要自行准备：

- 后端 `.env.production`，并向容器注入 `APP_ENV=production`。
- Docker Compose 服务、内部网络和数据持久化卷。
- Nginx 配置、前端构建目录和 HTTPS 证书。
- 浏览器可以访问的对象存储入口。

### 关键配置

- 容器内 `MYSQL_URL` 的主机使用数据库服务名，如 `mysql`；`REDIS_HOST=redis`、`QDRANT_HOST=qdrant`。
- 生产 `CORS_ORIGINS` 必填，按实际前端 Origin 设置，包含协议及端口，不带路径；禁止 `*`。
- 生产环境关闭 `/docs`、`/redoc` 和 `/openapi.json`。
- 前端创建 `.env.production` 并设置 `VITE_API_BASE_URL=/api`，执行 `npm ci`、`npm run build`，再部署生成的 `dist` 内容。
- Nginx 的 `/api/` 代理到 `http://backend:8000/`，保留末尾 `/` 以移除代理前缀；SSE 需要关闭 `proxy_buffering` 并配置合适的读取超时。
- 对象存储内部地址和公网签名地址分别配置。反向代理需保留签名所依赖的路径、查询参数及 Host。
- 首次上线按“启动依赖 → 构建后端 → 数据库迁移 → 启动后端和 Nginx”的顺序操作。
- 修改容器环境变量后需要重新创建容器；修改后端源码后需要重新构建镜像。

当前 Dockerfile 使用单个 Uvicorn worker。工作流 checkpoint 使用进程内 `MemorySaver`，多 worker、跨实例恢复或重启后的可靠续接需要先改为外部持久化 checkpoint。MySQL 中的 `workflow_runs` 状态记录不能替代完整执行检查点。

公网语音面试需要浏览器信任的 HTTPS 入口和麦克风授权；RTC 凭证及网络连通性也需单独验证。证书、配置和数据卷应分别安排续期与备份。

## 日志、探活与限流

- Loguru 输出时间、级别和代码位置；`app.log` 按 10 MB 轮转，保留 7 天；`app_errors.log` 按 10 MB 轮转，保留 30 天，归档使用 ZIP。
- 生产控制台输出 WARNING 及以上日志。容器部署如需保留文件日志，应额外挂载日志目录或接入日志采集。
- `/health/live` 只检查应用响应，不依赖外部服务。
- `/health/ready` 检查 MySQL `SELECT 1` 和 Redis `PING`；任一失败返回 503，不包含对象存储或模型 API 检查。
- 限流使用 Redis Lua 原子递增并首次设置过期，登录用户按用户 ID、未登录请求按 IP 分桶，超限返回 429。
- Redis 故障时降级为进程内限流，降级期间不保证跨实例统一额度。
- 客户端 IP 识别依赖可信反向代理正确设置 `X-Forwarded-For`，部署时需限制后端直连入口。

## 检查与测试

前端类型检查及构建：

```bash
cd agent-frontend-project
npm run build
```

后端在依赖安装、测试环境配置完成后可运行针对性测试：

```bash
cd agent-backend-project
python -m pytest tests/test_health.py tests/test_rate_limit.py -q
```

部分测试导入应用时会初始化客户端或缓存；执行前确认测试配置。`tests/test_smoke.py` 包含用户创建、文件上传等业务操作，应使用独立测试数据库及资源，不直接对生产环境运行。

## 当前边界与常见问题

- **知识卡等待时间**：当前图片和播客并行生成，但接口仍等待两项完成、保存附件和消息后再返回。“图片先展示、播客后台补充”尚未实现。
- **语音问答保存**：字幕先在前端维护，点击挂断后统一提交问答和时长；直接关闭页面不等同于完成保存。
- **画像更新延迟**：后台线程更新画像，后续请求可能短暂读取到旧值；线程任务不是可跨进程重启恢复的持久任务队列。
- **画像数组更新**：当前采用本次抽取结果覆盖旧数组，去重并限制数量，不是逐项增删；空数组不会直接清空原值。
- **环境变量缺失**：检查环境文件所在目录、进程的 `APP_ENV` 和是否存在重复定义；生产环境不要沿用开发密钥。
- **图片或音频 403**：检查对象存储签名地址、协议、路径、Host、桶名及链接有效期。
- **知识库检索无结果**：检查文档摄入是否完成、Embedding 凭证及维度、Qdrant 集合和用户隔离条件。
- **提示词缺失**：通过现有提示词管理功能准备所需模板；数据库迁移不代表完整业务数据和模板已经导入，部分流程仅提供代码内兜底提示词。

## 安全与许可证

请勿提交真实 `.env`、私钥、访问令牌、数据库备份、用户上传资料或聊天记录。`.gitignore` 只影响未跟踪文件；若凭证曾进入 Git 历史，还需单独处理历史并轮换相关凭证。

项目代码使用 [MIT License](LICENSE)。外部模型、云服务、SDK 及模型权重遵循各自的许可与服务条款。
