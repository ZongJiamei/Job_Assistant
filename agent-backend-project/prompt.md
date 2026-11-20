# 注意事项：提示词作可以作为起点，AI模型生成的结果差异大，有时需要反复调试。如果提示词跑不通，可以把我的代码发给AI，让它“理解现有逻辑后，再帮你实现功能”。学习的过程中重点是理解它怎么实现的，面试时能讲清楚思路，工作中能借助工具快速产出；

# 根据{{FastAPI}}初始化项目代码，要求如下：

1. 需要创建虚拟环境并激活，安装相关依赖；
2. 按路由层、校验层、业务层、数据库层四层组织代码；
3. 数据库层仅用内存字典模拟，不连接真实数据库；
4. 实现用户信息增删改查接口，用户包含{{id}}、{{username}}、{{password}}字段；
5. 密码使用{{passlib[bcrypt]}}做哈希加密，存储时不保留明文；
6. 复用{{Pydantic（v2）}}做请求/响应参数校验；
7. 代码简洁高效,并合理添加注释；

## 生成{{FastAPI}}统一错误处理代码

### 核心目标

报错前端中文可读、后端可定位

### 关键要求

1. 自定义业务/系统两类异常类
2. 标准化响应模型（含code/message/detail）
3. 注册全局异常处理器
4. 在用户信息接口中加上错误处理功能

### 实现步骤

自定义异常→响应模型→日志配置→全局处理器→业务示例

# 用FastAPI + SQLAlchemy 2.0 + MySQL 实现用户信息数据建模：

1. 定义 User 表（id 自增主键、username 添加唯一索引、password、create_time 自动填充当前时间）
2. 配置 MySQL 连接串 {{mysql_url}};
3. 集成 Alembic 管理表结构变更，支持修改表结构后一键同步到数据库

# 实现环境变量分层管理和日志体系

1. 环境变量分层：支持开发/生产。
2. 敏感信息只走环境变量/配置层，不写死在业务代码。
3. 建立日志体系：日志文件用于留痕与排障，避免多余日志。
4. 最后补齐忽略规则

# 在项目里完善稳定性保障：实现健康检查接口，并补齐基础冒烟测试。

要求：

1.  健康检查：实现 `/health` 接口，校验服务存活及数据库连通性，异常返回503。
2.  冒烟测试：用 `pytest` + `httpx` 编写用户接口测试用例。
3.  交付：说明改动文件及运行测试命令（`pytest tests/test_smoke.py -v`）。

# 安全实现注册接口，保持代码简洁：

1. 注册接口：新增 /auth/register，复用 UserService.create_user
2. 密码加密：bcrypt 哈希，禁止明文入库
3. 弱密码校验：黑名单 + 必须字母+数字 + 禁止包含用户名
4. 接口限流：固定窗口 + IP 维度，注册 5/min

## 实现登录接口：

- JWT鉴权全流程，包括：
    - 登录时使用PyJWT生成访问令牌（Access Token）和刷新令牌（Refresh Token）。
    - 使用鉴权保护接口，验证请求的合法性。
    - 当访问令牌过期时，自动使用刷新令牌获取新的访问令牌，并重试原请求，无需用户手动操作。
- token 密钥必须通过环境变量进行安全存储。

# 创建一个 需认证 的通用文件上传接口。该接口需 自动判断 文件类型：

- 如果是图片 ，则保存文件并 更新 用户数据库中的 avatar 字段。
- 如果是文档 ，则 只保存 文件。
- 存储逻辑 ：文件保存在按用户 ID 划分的目录中，并使用文件内容的 MD5 哈希值作为文件名以实现去重。
- 文件上传依赖: python-multipart==0.0.9

# 请使用 SQLAlchemy 2.0 语法，根据以下信息创建三个 ORM 模型：

1. 会话表 (sessions)

- id：主键，自增
- user_id：外键（关联 users.id），索引
- session_model：整数，非空（注释：0=学习，1=面试，2=笔记）
- title：字符串(255)，非空
- created_at：Unix 秒时间戳，非空，默认 `UNIX_TIMESTAMP()`（会话创建时间）

2. 消息表 (chat_messages)

- id：主键，自增
- user_id：外键（关联 users.id）
- session_id：外键（关联 sessions.id）
- select_model：整数，非空；选择模式：0=默认，1=知识精讲，2=刷题，3=简历优化，4=模拟面试，5=面试复盘
- request_id：字符串(64)，非空，索引
- request_text：MEDIUMTEXT，非空
- response_text：MEDIUMTEXT，非空
- file_extracted_text, 从文件中提取的完整文本(对话上下文用)
- created_at：Unix 秒时间戳，非空
- 要求：在 session_id 与 created_at 上创建复合索引

3. 面试记录表 (interviews)

- id：主键，自增
- session_id：外键（关联 sessions.id），同一会话/面试场景
- message_id：外键（关联 chat_messages.id），唯一；指向开启本次模拟面试的入口消息
- qa_object：JSON，列表中包含多条对象，非空；一问一答对象，字段约定见下方示例
- interview_duration：整数，非空，默认 0；累计面试时长（秒）
- status：整数，非空，默认 0，索引（0=进行中，1=已结束，2=异常终止）
- created_at：Unix 秒时间戳，非空，（面试开始）
- updated_at：Unix 秒时间戳，非空，（更新面试时间）
- 要求：在 session_id 与 message_id 上创建复合索引

`qa_object` 示例（JSON 内 `created_at` 为 Unix 秒，可与表字段对齐）：

```json
[
    {
        "id": "uuid",
        "question": "...",
        "answer": "...",
        "created_at": 1717171717
    }
]
```

# 创建 资源元数据表：统一管理音频、文件、图片，MD5实现用户级去重

CREATE TABLE `resources` (
`id` bigint NOT NULL AUTO_INCREMENT COMMENT '资源主键ID',
`resource_type` tinyint NOT NULL COMMENT '资源类型：0=文件，1=图片，2=音频',
`storage_scene` tinyint NOT NULL DEFAULT '0' COMMENT '存储场景：0= 长过期时间（1个月），1= 短过期时间（2小时）；2=只提取内容不存原文件/音频',
`upload_purpose` tinyint NOT NULL DEFAULT '0' COMMENT '上传用途：0=普通资源，1=用户头像',
`file_name` varchar(255) NOT NULL COMMENT '用户上传原始文件名',
`file_hash` varchar(64) NOT NULL COMMENT '文件MD5，去重核心字段',
`storage_path` varchar(512) NOT NULL COMMENT 'MinIO对象存储路径',
`user_id` bigint NOT NULL COMMENT '上传用户ID',
`expire_time` datetime DEFAULT NULL COMMENT '资源过期时间',
`create_time` datetime DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
PRIMARY KEY (`id`),
UNIQUE KEY `uk_file_hash_user_id` (`file_hash`,`user_id`) COMMENT '用户+MD5联合去重'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='资源元数据表';

# 请按“元数据与文件解耦”架构，完成 MinIO 对象存储改造。

目标：

- MySQL resources 存元数据；
- MinIO 存原文件；
- /upload/file 接口路径不变。

要求：

1. 保留去重规则：UNIQUE(file_hash, user_id)（代码层可预查，数据库兜底）。
2. 上传改为 MinIO put_object；storage_path 格式：minio://{bucket}/{object_key}。
3. storage_scene=2：只提取文件内容，不上传原文件。
4. 新增 upload_purpose 入参（0=general，1=avatar），仅 upload_purpose=1 且图片类型时更新 users.avatar。
5. 创建 MinIo 客户端，并在环境变量中配置连接变量。
6. 教学/运行分离：
    - upload_service.py 保留旧本地逻辑（不运行）；
    - 新建 upload_service_minio.py 作为运行逻辑；
    - /upload/file 路由切到 upload_service_minio.py。
7. 新增过期清理：每天03:00扫描 expire_time，先删 MinIO 对象，再删元数据；
8. 更新 requirements（minio 依赖）。
9. 代码简洁：职责单一、注释清晰、无冗余代码。

# 请在现有 FastAPI 项目中实现并完善会话与聊天接口，严格遵守以下语义与约束：

## 核心语义

1. `ChatMessage.request_text/response_text` 是聊天正文主字段；
2. `request_segments/response_segments` 只存附件段（`file/image/audio`）；
3. 用户提问可带附件；AI 回复可带文本或附件（文本进 `response_text`，附件进 `response_segments`）；
4. 聊天消息返回需包含 `status` 与 `interview_id`，用于前端面试卡片逻辑；
5. `Interview` 表包含 `user_id`，获取面试记录需要根据`interview_id`+`user_id`查询。

## 需要实现/确认的接口

1. `GET /sessions?page=&page_size=`：会话列表分页（按当前用户）
2. `POST /sessions`：创建会话主题（title + session_model）
3. `PUT /sessions/{session_id}`：编辑会话标题
4. `DELETE /sessions/{session_id}`：删除会话(级联删除)
    - 删除 session
    - 删除该 session 下 `chat_messages`
    - 删除关联 `interviews`
    - 解析消息 segments 收集 `resource_id`
    - 删除 `resources`中文件元信息与对象存储文件
5. `GET /sessions/{session_id}/messages?page=&page_size=`：分页获取聊天消息
    - 返回：`request_text/response_text` + `request_segments/response_segments` + `status/interview_id/created_at`
6. `GET /interviews/{interview_id}`：按 `interview_id` 获取面试详情文本（含 `qa_object`）

# 请按“三层架构”实现AI聊天流式响应：

目标：

- 实现接口：`POST /sessions/{session_id}/stream-chat`（SSE）

架构要求：

## 通过 langchain 实现下面三层功能：

1. 模型层（llm.py）：只负责 provider -> 模型实例
2. 提示词层（prompt_layer.py）：只负责 Prompt + 链路组装
3. 记忆层（memory.py）：负责从数据库查询多轮历史对话记录，构建并拼接成最终的上下文（Context），然后再发送给大模型。

## 核心需求

FastAPI 中实现提示词版本管理：支持多智能体、公共模板、一键回滚、Redis缓存。

### 数据表 (PromptTemplate)

- **PromptTemplate 表**：
    - agent_name: VARCHAR(64) NULL（公共模板此字段为空）
    - scene: VARCHAR(64) NOT NULL
    - template_type: INT（1=私有, 2=公共）
    - template_content: MEDIUMTEXT
    - variables: VARCHAR(512)（JSON格式变量列表）
    - version: INT（整数自增）
    - is_active: INT（0/1，控制生效版本）
    - description: VARCHAR(255)（版本说明）
    - created_at: BIGINT

### 关键规则

- 公共模板：agent_name=NULL, template_type=2
- 私有模板：agent_name有值, template_type=1
- 同一(agent_name,scene)下版本独立
- 同一(agent_name,scene)下仅一条is_active=1

### 服务类 (PromptTemplateManager)

实现计算下一版本、启动加载模板到Redis（私有Key为{agent}:{scene}，公共Key为**common**:{scene}）、从Redis读取模板、拼接公共和私有模板、以及支持一键回滚等核心功能。

### API端点 (4个)

- GET /prompt/templates/{agent_name}/{scene}
- POST /prompt/rollback（body: template_id）
- GET /prompt/config/agents

````

### 配置
- AGENT_CONFIG：7个智能体映射
- Redis：支持host, port, db, password
- 缓存Key：prompt:templates:active

# 提示词变量注入设计思想

## 1. 数据存储层
创建 user_profiles 表存储用户背景：
 - id: 主键
 - user_id: 用户ID（外键）
 - target_job: 目标岗位
 - years_experience: 工作经验
 - target_level: 目标等级
 - target_skills: 已掌握技能（JSON数组）
 - weak_topics: 薄弱点（JSON数组）
 - created_at: 创建时间戳

## 2. 提示词拼接设计
**分层思想**：公共模板（通用规则）+ 私有模板（Agent指令）+ 动态注入用户信息变量 = 完整提示词
- 版本控制：每个Agent可独立更新

## 3. 提示词注入设计
**三层处理流程**：
1. 验证层 - 安全检查（防注入、长度限制）
2. 转换层 - 数据格式化（数组转文本、默认值处理）
3. 填充层 - 占位符替换（{target_job} → 实际值）

# 实现 RAG 文件向量化入库

新建 app/rag/core.py，对外只暴露 `ingest_file`。

流水线：解析 → 清洗 → 分类 → 分块 → 向量化 → 写 Qdrant。

## 要求
1. **解析**：PDF(PyPDF2) / DOCX(python-docx) / TXT，字典分派；不支持类型抛异常。
2. **清洗**：去零宽字符、合并空白、压缩多换行、删独立页码行。
3. **分类**：resume / study_material / general，按关键字计分，显式值优先。
4. **分块**：滑动窗口 size=500、overlap=50，回退到句子终止符（。！？\n）切分，MD5 去重。
5. **向量化**：DashScope `text-embedding-v4`，维度 1024，每批 10 条，按 text_index 对齐顺序。
6. **写库**：Qdrant collection=`knowledge_chunks`，余弦距离，不存在自动建；point.id=uuid4，payload 含 text/user_id/doc_category/file_name/chunk_index。

## 约束
- 配置走 settings（dashscope_api_key、qdrant_host、qdrant_port）
- 单文件聚合，不过度抽象



背景：app/rag/core.py 用 PyPDF2 解析 PDF，扫描版抽不出文字。

请升级 PDF 解析链路：

1. 解析器替换：PyPDF2 → pypdfium2
。requirements.txt 同步
增删，并加 volcengine SDK。，pillow

2. 扫描版判定：在 _parse_pdf 里先用 pypdfium2 抽文字，平均每页字符数
   低于 20 视为扫描件，走 OCR 兜底；否则直接返回。

3. OCR 单独成文件 app/rag/ocr.py，对外只暴露 ocr_pdf(path)。内部三步：
   pypdfium2 按 150 DPI 渲染每页为 PNG → base64 上送 VisualService 的
   OCRNormal → 取 data.line_texts 按行拼接为全文。

4. 凭证：settings.py 新增 volc_access_key / secret_key / region。



目标：把现有文本切片升级为递归智能切片，并增强 Word 文档结构识别，
代码做最小改造，只修改 core.py

具体要求：
1. 引入 RecursiveCharacterTextSplitter。
2. DOCX 提取时识别 Heading 1 / Heading 2 / Heading 3，并分别注入 # / ## / ### 标题标记。
3. 新的切片分隔符按以下优先级：
   \n### 、\n## 、\n# 、\n\n、\n、。、！、？、；、，、空格、字符兜底。
4. 其余的业务逻辑都保留。


优化切片数据的存储方式：

**核心功能：切片数据分两份存储**
- Qdrant：只存向量 + 检索过滤字段（user_id、doc_category 等），不存原文
- MySQL knowledge_chunks：存切片原文（text、chunk_index、char_count），关联已有的 resources 表

两边通过同一个 vector_id 关联：入库时生成 UUID 同时写入 Qdrant Point id 和 MySQL vector_id 字段。

**实现要点**
-创建一个 chunk_store.py 需实现：save_chunks
- RagService 增加 db 和 resource_id 入参，写完 Qdrant 后调 save_chunks 再 commit

请结合我的项目现有代码实现。

# 实现 RAG 检索模块：用户提问 → 找到最相关的知识库片段

核心思路：
检索时把问题也变成向量，
在 Qdrant 里找距离最近的 N 个片段（向量空间找近邻）。

原文回查：fetch_chunks_by_vector_ids 已在 chunk_store.py 实现，用它回查 MySQL

新建 app/rag/retriever.py，对外只暴露一个函数 search_similar_chunks，
检索必须带 user_id 过滤。
- 分数阈值过滤（低于 0.4 丢弃）
- 单条 text 截断（超过 800 字截断）

# 请实现 RAG 对话链路：意图判断、资料注入、来源展示。

目标：
用户提问时按需检索知识库，把命中的知识片段注入本轮上下文；前端能看到回答来源，刷新历史后仍能回显，但数据库不重复保存知识块全文。

实现要点：
1. 用 should_retrieve(request_text) 做轻量意图判断，跳过空输入、极短输入、确认语、礼貌语和推进语。
2. 需要检索时调用 search_similar_chunks(query, user_id, db, top_k=3)，按 user_id 隔离资料，得到 retrieved_chunks。
3. 用 format_retrieved_chunks(retrieved_chunks) 生成 retrieved_text，并作为 rag_context 拼到本轮用户问题前。
4. build_rag_system_prompt 只补充 RAG 回答规则。
5. SSE done 返回完整 sources：chunk_id、resource_id、chunk_index、file_name、score、text。
6. 在 ChatMessage 表中新增 reference_sources 字段，用来存储 ：chunk_id、score
7. 历史消息接口根据 reference_sources 回查 knowledge_chunks 和 resources，重新拼出 sources；知识块已删除时返回“该参考片段已被删除”。

验收标准：
该检索的问题能基于资料回答；无意义输入会跳过检索；前端和历史消息都能展示 sources；数据库不重复保存知识块全文。

#封装短期记忆的读取逻辑
功能目标 ：
实现一个专门读取短期记忆的服务，把“怎么查历史”的逻辑和主业务流程分开。

设计思路 ：
创建一个 InstantMemory 类，它负责从数据库查询最近的聊天记录，并按字符预算做裁剪，最后转换成 LangChain 能识别的消息格式。再用一个 MemoryService 作为统一入口，为后续扩展工作记忆和长期记忆预留位置。

重点函数/修改 ：
在 app/services/memory_service.py 中实现 InstantMemory.load() 方法，核心逻辑是： 先按 create_at 倒序查最近 8轮 → 再用 _fit_char_budget 做字符裁剪 → 最后调用 build_chat_history_from_rows 格式化输出 。

# 任务：构建工作记忆模块

**目标文件：** `app/services/memory_service.py`


## 一、整体思路

- **读的时候**：优先从 Redis 读取工作记忆（原文 + 摘要）。如果 Redis 无数据，则从 MySQL 加载历史作为冷启动。
- **写的时候**：追加新对话。当总长度超过阈值时，同步触发总结，并裁剪原文。


## 二、读取：Redis 优先，MySQL 兜底
需要将 redis 客户端封装成一个文件，方便调用
在 `MemoryService.load_context()` 中：

1.  先调用 `WorkingMemory.get()` 从 Redis 读数据 (`raw` 和 `summary`)。
2.  如果 `raw` 有内容，直接使用。
3.  如果 `raw` 为空（新会话、过期或 Redis 故障），则回退到 `InstantMemory` 从 MySQL 加载历史记录。

## 三、写入与总结：

在 `WorkingMemory.append_turn()` 中：

1.  AI 回答完后，将本轮的用户和 AI 消息追加到 `raw` 数组中。
2.  计算 `raw` 中所有消息的总字符数。
3.  如果总字符数超过 (8000字)，则执行总结：
    a.  保留最近的  (6条) 消息在 `raw` 中。
    b.  将更早的消息和旧摘要一起传入 `quick_summarize` 生成新摘要。
    c.  将新的 `raw` (6条消息) 和新摘要写回 Redis。
4.  如果未超过字数限制，则只更新 `raw`，摘要不变。

## 四、关键设计要点

1.  **读降级**：Redis 无数据时，自动从 MySQL 加载，保证对话连续性。
2.  **摘要限长**：通过提示词引导模型将摘要控制在 500 字以内，保证摘要信息的完整性。
3.  **按需总结**：只有在历史消息累积到一定长度时才触发总结，避免频繁调用 LLM。
4.  **Redis 异常不抛错**：所有 Redis 操作捕获异常后返回空值，保证主流程的稳定性。


## 五、需要实现的方法

- `WorkingMemory.get()`：读取 `raw` + `summary`，自动续期，异常时返回空结构。
- `WorkingMemory.append_turn()`：追加消息，并在需要时同步触发总结和裁剪。
- `MemoryService.load_context()`：实现 Redis 优先、MySQL 兜底的加载策略。


## 六、约束

- 摘要函数：`app.services.memory_service.quick_summarize`
- 阈值：保留最近 3 轮对话（6条消息），原始消息总长超过 8000 字符时触发总结。
- 摘要上限：500 字
- TTL：8 小时，每次读写后自动续期。
- Key 格式：`memory:working:{user_id}:{session_id}`

# 实现长期记忆功能，

## 任务一：扩展用户画像数据模型
在 UserProfile ORM 模型中新增四个字段：
- learning_goal: 字符串，可为空
- learning_style: 字符串，可为空
- interview_focus: JSON 数组，可为空
- long_term_summary: 长文本，可为空
同步更新 user_profile_service.py 中的 create_or_update 和 get_profile_dict 方法支持这四个字段。

## 任务二：实现 LongTermMemory 服务类
新建 long_term_memory.py，实现以下能力：
1. load_memory_context(user_id, ...) → 从数据库读取用户画像，返回格式化的 memory_text 字符串
2. should_write(text, user_id) → 使用 fastembed + BAAI/bge-small-zh-v1.5 做语义相似度判断，
   判断用户消息是否属于"画像写入意图"（即用户在表达关于自己目标、偏好、方向的信息）
3. submit_profile_update_async(user_id, request_text, context) → 在后台线程中调用大模型，
   从对话上下文抽取结构化用户信息，更新 UserProfile 对应字段

## 任务三：MemoryService 接入长期记忆
在 memory_service.py 的 load_context 方法中：
- 初始化时挂载 LongTermMemory
- 调用 load_memory_context 获取画像文本
- 如果有画像文本，将其包装为 LangChain SystemMessage 插入 history_messages 列表最前面
- 新增 enable_long_term 开关参数，默认 True

## 任务四：prompt_layer 合并 SystemMessage
在构建最终 system_prompt 之前：
- 从 history_messages 中提取所有 SystemMessage 的内容
- 将提取后的内容从 history_messages 中移除
- 将提取内容追加合并到 system_prompt 末尾，用两个换行分隔

## 任务五：stream_chat_service 加入意图判断和异步更新
在流式对话服务中：
- 收到消息后，先调用 LongTermMemory.should_write 判断意图
- 命中画像写入意图时跳过 RAG 检索
- 流式输出完成后，构建包含最近 4 条历史消息和本轮 AI 回复的上下文，
  调用 LongTermMemory.submit_profile_update_async 异步触发画像更新

请按顺序逐一实现，每完成一个任务后告诉我，并说明关键实现细节。


# 长期记忆 & 短期记忆 测试清单

- [ ] 在同一会话中连续发送多条消息，验证短期记忆从 MySQL 加载并触发上下文裁剪日志。
- [ ] 发送用户信息写入长期记忆，验证数据库对应字段写入成功。
- [ ] 发送需要查询的用户信息，验证回答是否包含用户信息。
- [ ] 发送无关闲聊，验证不触发用户信息读取/写入。
- [ ] 发送文档/简历类问题，验证触发 RAG 检索而非用户信息写入。


实现一个最小学习测评工作流，并使用 LangGraph 做流程编排。

业务目标：
1. 前端调用接口提交学习测评需求。
2. 后端根据用户要求生成结构化题目 JSON，返回给前端渲染答题表单。
3. 用户提交整套答案后，后端统一完成评分、逐题点评、薄弱点提取和学习建议。
4. 整个流程跨两次 HTTP 请求，通过 run_id 和 workflow_runs 状态表保存、恢复流程状态。

数据库要求：
1. 在ORM 模型 中 新增 workflow_runs 表。
2. 核心字段包括 run_id、user_id、session_id、workflow_type、status、state_json、error_message、created_at、updated_at、completed_at。
3. state_json 用于保存完整工作流状态，支持第二次请求恢复题目和继续评分。

状态定义：
新建 LearningWorkflowState，只保留当前闭环必需字段：
- run_id、user_id、session_id、request_text、provider、question_count
- quiz、answers、evaluation、score、weaknesses、review、status

LangGraph 流程图设计：
1. 启动图：prepare_learning_context -> generate_quiz -> END。
2. 提交图：evaluate_and_review -> END。
3. prepare_learning_context 只做轻量状态标记。
4. generate_quiz 调用 LLM 生成结构化题目 JSON。
5. evaluate_and_review 调用 LLM 一次性完成评分、点评、薄弱点提取、学习建议生成。


接口要求：
1. POST /learning-workflows/start：入参 session_id/request_text/question_count/provider，返回 run_id/status/quiz
2. POST /learning-workflows/{run_id}/submit：入参 answers，返回 run_id/status/score/evaluation/weaknesses/review
3. GET /learning-workflows/{run_id}：返回 run_id/status/state

前后端边界：
1. 后端仅返回标准化 quiz JSON。
2. 前端根据题目类型渲染对应表单组件。
3. 用户仅提交 question_id 和对应答案 value。

封装工具函数：
JSON 解析工具函数，解析模型返回的JSON 数据

# 实现流程总控路由：

1. **目标**：新增 `POST /agent/tasks/start` 作为流程总控入口，根据前端传入的 `agent_name` 决定启动工作流或走通用聊天。
2. **路由策略**：先校验 `agent_name`，再执行“关键词快筛 + 语义兜底”。命中 `required_keywords` 直接进工作流；未命中时调用 `classify_intent()` 对当前工作流的 `intent_examples` 做确认；仍未命中则走通用聊天。
3. **当前规则**：`quiz_generate_workflow -> learning_quiz`，关键词覆盖“题、出题、刷题、练习、测验、测评、小测、面试题”等出题意图。
4. **关键文件**：`app/schemas/orchestrator_schemas.py` 定义入参；`app/services/orchestrator_service.py` 定义 `WORKFLOW_ROUTE_RULES` 和 `OrchestratorService`；`app/routes/orchestrator_routes.py` 暴露总控接口。
5. **关键函数**：`OrchestratorService.route(agent_name, request_text)` 只做路由判断；`OrchestratorService.start_task(...)` 负责调用 `LearningWorkflowService.start()` 或返回聊天标记；聊天分支由路由层复用 `StreamChatService.stream_chat()`。
6. **性能优化**：在 `app/main.py` 的 `lifespan` 中启动后台线程调用 `SemanticIntentClassifier.get().warmup()` 预热语义模型，避免模型下载或缓存异常阻塞应用启动；明确出题请求优先走关键词快筛，减少不必要的向量模型调用。
7. **扩展方式**：新增工作流时，只需新增一条 `WorkflowRouteRule`，配置 `workflow_type`、`required_keywords`、`intent_examples` 和阈值，并新增加对应服务调用分支。


# 请把现有学习测评工作流改造成 LangGraph interrupt + checkpoint 案例，要求保留现有接口和业务表。

核心设计：
1. 新增 app/agent/workflows/checkpoint.py：
   - get_workflow_checkpointer() 返回全局 MemorySaver。
   - build_thread_config(thread_id) 返回 {"configurable": {"thread_id": thread_id}}。
3. run_id 同时作为 workflow_runs.run_id 和 LangGraph thread_id。
4. WorkflowRun 只保存业务快照，checkpoint 只保存 LangGraph 执行现场。

学习图结构：
generate_quiz → wait_user_answer → evaluate_answer → finalize_result → END

核心节点：
1. generate_quiz：调用 LLM 生成 quiz，status 设置为 waiting_answer。
2. wait_user_answer：调用 interrupt({"quiz": quiz}) 暂停；恢复后接收 answers，status 设置为 grading。
3. evaluate_answer：调用 LLM 根据 quiz 和 answers 评分，输出 evaluation、score、weaknesses、review。
4. finalize_result：设置 status 为 completed。

服务层：
1. start()：
   - 生成 run_id。
   - 创建 WorkflowRun，状态 created。
   - 用 build_thread_config(run_id) 启动完整图。
   - 图执行到 interrupt 后，通过 graph.get_state(config).values 获取 quiz 快照。
   - 更新 WorkflowRun 为 waiting_answer。
   - 返回 run_id、status、quiz。

2. submit_answer()：
   - 校验 run_id、workflow_type、status=waiting_answer。
   - 先更新 WorkflowRun 为 grading。
   - 用 Command(resume=answers) 恢复同一个 graph thread。
   - 图继续执行评分和完成。
   - 更新 WorkflowRun 为 completed。
   - 返回 score、evaluation、weaknesses、review。


# 请在现有学习测评工作流中实现动态提示词和消息持久化功能：

1. 出题提示词通过 `prompt_template_manager.get_full_prompt("quiz_generate_workflow", db)` 获取。
2. 评分提示词通过 `prompt_template_manager.get_full_prompt("learning_evaluator",  db)` 获取。
3. 出题 AI 返回 JSON，题目 `type` 使用前端控件类型：`radio`、`checkbox`、`textarea`。
4. 评分 AI 返回 JSON，必须包含 `display_text`（中文点评文本）、`score`、`items`、`weaknesses`、`review`。
5. 出题完成后写入一条 `chat_messages`：
   - `request_text` = 用户出题请求
   - `response_text` = `"已完成出题，请完成后提交答案。"`（固定值）
   - `response_payload` = 完整 quiz JSON
   - `request_id` = `"{run_id}:quiz"`
6. 评分完成后不新增消息，而是更新第5步那条消息：
   - `response_text` = 最终评分展示文本（优先用 `display_text`，过短则兜底拼接）
   - `response_payload` = `None`
7. 新增 `chat_messages.response_payload` JSON 字段，历史消息接口返回该字段。
8. 验证标准：启动出题生成表单 JSON，提交答案后原消息变为点评文本，`response_payload` 为空，历史接口正常返回。


# 任务：给项目补上 A2A 消息信封（最小改动）

## 改动清单

### 1. 新建 `app/agent/a2a/envelope.py`
`A2AEnvelope`（Pydantic v2）字段：
- `from_agent: str`（必填）
- `payload_type: str`（必填）
- `payload: dict[str, Any]`（default_factory=dict）
- `next_agent: str | None`（默认 None）
- `confidence: float`（默认 1.0，Field(ge=0.0, le=1.0)）

### 2. 新建 `app/agent/a2a/__init__.py`
导出 `A2AEnvelope`，`__all__ = ["A2AEnvelope"]`

### 3. 修改 `app/agent/workflows/state.py`
`LearningWorkflowState.status` 下方新增：
`a2a_envelope: dict[str, Any] = Field(default_factory=dict, description="A2A 契约信封")`
（用 dict 因 LangGraph State 需 JSON 可序列化）

### 4. 修改 `app/agent/workflows/learning.py` 的 `create_evaluate_and_review_node`
- 函数内 `from app.agent.a2a import A2AEnvelope`
- `weaknesses = [...][:5]`（截断从 return 移至列表推导式尾部）
- `review = str(...)` 下方插入：
```python
has_weakness = bool(weaknesses)
envelope = A2AEnvelope(
    from_agent="learning_evaluator",
    payload_type="weak_points",
    payload={"score": score, "weaknesses": weaknesses, "review": review},
    next_agent="difficulty_learner" if has_weakness else None,
    confidence=0.9 if has_weakness else 0.4,
)
````

- return 中 `"review"` 下方加 `"a2a_envelope": envelope.model_dump(),`

## 业务规则

有薄弱点 → `next_agent="difficulty_learner"`，`confidence=0.9`；无 → `None`，`0.4`。`payload` 只放 `score` / `weaknesses` / `review`。

# 添加加 A2A 接力调度校验工具

## 改动清单

### 1. 新建 `app/agent/a2a/dispatcher.py`

纯函数 decide_next_agent(envelope) -> str | None，串行判断：

- confidence < 0.6 → next_agent 为空 ，返回 None
- 不在白名单 HANDOFF_RULES ，返回 None
- 通过 → 打印 "接力放行"，返回 next_agent
  白名单初始内容：{"learning_evaluator": ("difficulty_learner","note_archiver")}

### 2. `app/agent/a2a/init.py`

导出 decide_next_agent，更新 **all**。

### 3. `app/services/learning_workflow_service.py` 的 `submit_answer`

在 final_state["run_id"] = run.run_id 下方加：

- 读 final_state["a2a_envelope"]
- 调 decide_next_agent（try/except 静默降级）
- 写入 final_state["next_agent"]

### 4. `app/schemas/learning_workflow_schemas.py`

LearningWorkflowSubmitResponse 加字段：
next_agent: str | None = Field(default=None)

### 5. `app/routes/learning_workflow_routes.py`

路由构造响应时透传 next_agent=state.get("next_agent")。

# 实现一套**轻量、解耦、可复用的全局自动重试机制**，专注解决 LLM 调用、网络抖动等瞬时偶发故障，避免过度设计。

## 实现要点

### 1. 通用重试核心

新建重试工具类，提供全局可复用能力：

- 配置默认执行2次（首次执行 + 自动重试1次），适配绝大多数场景。
- 提供通用执行方法，支持自定义重试逻辑，适配特殊节点差异化重试需求。
- 失败自动重试，同步记录重试次数、异常节点；彻底失败则抛出异常，不耦合业务落库逻辑。

### 2. 统一失败状态封装

封装通用失败落库方法：统一更新失败状态、记录报错节点与错误信息，标准化失败数据，方便问题排查。

### 3. 业务接入方式

在出题、评分等依赖大模型的不稳定节点接入重试能力：

- 用全局重试方法包裹节点执行逻辑，实现无感自动自愈。
- 重试彻底失败后，由业务层统一完成状态落库与异常抛出。

## 设计底线

- 重试组件保持纯粹，只做重试逻辑，零业务耦合。
- 业务差异化处理、状态持久化，全部交由业务层与状态层实现。
- 只解决当下核心问题，不提前堆砌未来不确定的复杂能力。

# 请实现一个轻量的 A2A 智能体接力机制：

专家 Agent 只生成 A2AEnvelope 表达接力意图，不直接调用下游 Agent；
dispatcher.py 只负责白名单、置信度和 next_agent 校验；
新增统一派发服务 A2AHandoffService，负责接收信封、调用 dispatcher 校验、根据 next_agent 查找 handler，未实现 handler 时返回 pending；
总控 OrchestratorService 只触发统一派发入口，不写具体下游业务逻辑；学习测评完成后生成 learning_evaluator -> note_archiver 的信封，并在提交答案响应中返回 handoff_result。要求代码轻量、职责清晰、方便后续新增 Agent handler。

# 请在现有学习测评功能中实现 note_archiver 笔记智能体。

核心设计：
note_archiver 作为测评完成后调用该智能体生成笔记，由 A2A 派发机制触发。
这样笔记生成失败时，不会影响测评流程已经完成的状态。

触发规则：
只有当测评结果中存在 weaknesses 时，学习测评智能体才通过 a2a_envelope
声明需要接力给 note_archiver。没有薄弱点时，不触发笔记智能体。

实现重点：
新增 NoteArchiveService，负责把完整工作流 state 转换成笔记 JSON。
它支持直接接收 state，也支持通过 run_id 读取 workflow_runs.state_json。

重点函数：

- archive_from_state(user_id, state)
- archive_from_run(user_id, run_id)

重点字段：

- weaknesses
- a2a_envelope
- title
- content
- tags
- metadata

输出要求：
note_archiver 返回一份可保存、可渲染、可检索的笔记 JSON，其中 content 是
Markdown 正文，并包含“测评概览、薄弱点总结、错题复盘、复习建议”四部分。

# 请在现有学习测评功能中实现笔记归档能力：

note_archiver 只输出 Markdown 正文，不要求 JSON；NoteArchiveService 在调用模型前注入 、{weak_topics}、{question_count} 等模板变量，调用后从 Markdown 提取标题、补齐 tags 和 metadata，组装成 {title, content, tags, metadata} 结构，若正文残留未替换占位符则不允许保存。

新增 notes 表（user_id、session_id、source_run_id、note_type、title、content、tags、metadata、created_at、updated_at），对 user_id + source_run_id 建唯一约束，ORM 属性用 metadata_json 避免与 SQLAlchemy 内部 metadata 冲突。

NoteService 只暴露 save_learning_quiz_note(user_id, session_id, source_run_id, archive)：按唯一约束字段查询是否已有笔记，有则返回、没有则创建，成功后只把 note_id 和 note_status 写回 workflow_runs.state_json。

A2AHandoffService 的 note_archiver handler 依然只做编排，先生成再保存。

提交答案接口给 OrchestratorService.dispatch_a2a_handoff(...) 传入可选的 background_tasks 参数，把这次 A2A 接力放到后台执行，避免笔记模型调用导致接口超时；不传该参数时保持原来的同步派发，路由层不直接调度具体下游 Agent。

# 实现笔记管理 CRUD 功能。

设计思路：

1. 按项目现有分层新增 schemas、services、routes 文件，路由接收参数、参数校验和响应组装，业务逻辑放入 service。
2. 所有查询和修改必须按 user_id 隔离，避免越权访问。
3. 列表接口支持分页，并可按 note_type、keyword 过滤。
4. 代码保持简洁，只添加必要注释，不做额外抽象和无关重构。

# 请实现“面试主考官智能体面试前准备”功能。

当总控接口收到 agent_name="interview_host" 时，进入面试主考官工作流。

工作流流程：

1. 校验当前用户的面试会话。
2. 查询当前用户最新上传的简历资源，条件是 doc_category="resume"。
3. 根据简历 resource_id 查询 knowledge_chunks，按 chunk_index 升序拼接简历正文。
4. 调用 InterviewHostAgent，让大模型从简历中提取：
   target_job、target_level、target_skills、weak_topics、opening_question。
5. 读取 interview_host 的提示词模板。
6. 把提取出的变量注入到模板中的占位符。
7. 返回简历资源信息、提取变量、注入后的面试主考官提示词和开场问题。

代码要求：
总控只负责分发。
工作流负责串联流程。
Agent 只负责调用大模型提取变量。
在提取变量和生成最终提示词时各打印一次日志，方便调试。

# 在现有项目实现语音面试前简历背景确认功能。

目标：
用户开始模拟面试时，后端先根据用户输入或简历生成可编辑的 background，返回 pending_confirmation 给前端；前端确认后调用 POST /interviews/confirm，后端再创建正式 Interview 并返回 interview_id。

设计：
采用两阶段流程。
第一阶段只生成待确认背景，并保存到 WorkflowRun.state_json。
第二阶段根据用户确认后的 background 重新生成主考官 prompt，创建 ChatMessage 和 Interview。

要求：

1. 新增 InterviewService 处理确认后创建面试的业务逻辑。
2. background 字段全部用字符串，方便前端用单行文本框展示。
3. 在 interviews 表新增 interview_host_prompt 字段，只保存确认后重新生成的主考官提示词。
4. ChatMessage 将确认的聊天消息记录更新到该表中，只作为面试入口消息。
5. 同一个 run_id 只能确认一次。

background 字段：
target_job、target_level、years_experience、target_skills、project_experience、weak_topics、opening_question。

最后请说明改动文件、接口流程和主功能测试方式。

# 请在现有 面试系统中接入 AI 语音面试后端功能。

要求：

1. 复用现有 POST /interviews/confirm，用户确认面试背景并创建 Interview 后，自动启动火山 RTC AI 面试官。
2. 复用 Interview.interview_host_prompt 作为 AI 面试官系统提示词。
3. 复用 Interview.qa_object 保存最终问答文本，不新增数据库表。
4. 新增 VoiceInterviewService，封装 StartVoiceChat、StopVoiceChat 和结果落库逻辑，不要把 RTC 逻辑写在 route 中。
5. 新增 POST /interviews/{interview_id}/voice/finish，用于挂断后停止 RTC AI，并保存 qa_object、interview_duration，设置 status = 1。
6. 语音面试使用 interview_id 绑定：
    - TaskId = voice*interview*{interview_id}
    - BotId = ai*interviewer*{interview_id}
7. confirm 成功后返回前端入房参数 voice。
8. 敏感信息和环境相关配置从 settings/env 读取，不要写死密钥。
9. 保留必要中文注释和关键日志，不要重构无关代码。

# 将固定 RTC Token 改为服务端动态签发

背景：VoiceInterviewService 用 StartVoiceChat 拉起 AI Bot，前端用返回的 app_id、room_id、user_id、rtc_token 入房。固定 RTC_TOKEN/RTC_ROOM_ID/RTC_USER_ID 只适合本地调试。

要求：

1. 配置了 RTC_APP_KEY 时，用官方算法在后端签发 Token；未配置则回退固定 RTC_TOKEN、RTC_ROOM_ID、RTC_USER_ID。
2. 响应仍为 app_id、room_id、user_id、bot_id、rtc_token；禁止把 RTC_APP_KEY 返回前端。
3. 动态模式 room*id=`voice_interview*{interview*id}`，user_id=`user*{user_id}`；Start/StopVoiceChat 必须同一套规则。
4. 新增 `app/utils/rtc_util.py`（不要放到 services），对照官方 AccessToken.py。Token=`001`+app_id+base64(pack(消息)+pack(签名))。消息小端写入 nonce、issuedAt、expireAt、roomId、userId、权限 map；HMAC-SHA256(AppKey, 消息)。权限含发布流(0，自动带音/视/数据 1/2/3)和订阅流(4)。过期读 RTC_TOKEN_EXPIRE_SECONDS，默认 7200。
5. 改 `voice_interview_service.py`、`settings.py`、`env.example`。注释只解释二进制 pack 与签名，避免过度封装。

测试：有 AppKey 时 Token 以 `001`+24 位 AppID 开头，每场面试房间不同；无 AppKey 时走固定 Token。确认与挂断房间一致。

# 难点讲解智能体（知识卡一期）

## 整体思路

用户提出知识点卡点，系统不返回长文本，而是**自动生成一张结构化知识卡图片**存入会话，解决文字零散、难记忆、配图不稳定问题。
入口：请求携带 `agent_name=difficulty_learner` 即可进入专属流水线。

## 核心执行流程

1. 整理知识卡：一次 LLM 调用（`prepare_card`），从用户原话 + 可选面试问答整理出卡原料（**最多 3 个难点**）
2. 模板出图：代码拼接绘图 prompt（竖版信息图、短文案、少量图标、不杂乱；不生成漫画分镜）
3. 资源落库：调用 Seedream 出图，MinIO 永久存图、自动去重
4. 会话回显：生成带 `resource_id` 的图片消息，读历史时自动续签过期链接
5. 返回结果：`run_id`、状态、知识卡基础信息（title / resource_id / image_url）

## 架构分工（核心解耦）

1. Agent：`prepare_card` + `build_image_prompt`，不碰接口、数据库、出图 API
2. Service：流水线编排、失败重试、落库、写聊天消息
3. 路由隔离：Orchestrator 命中 `difficulty_learner` 走独立工作流，不进普通流式对话
4. 复用：RetryExecutor、WorkflowRunService、UploadService.save_bytes、SessionService

## 核心数据说明（极简）

1. 知识卡原料：`title` / `topic` / `summary` / `points`(≤3，含 title+tip)
2. 统一任务标识：`difficulty_card`
3. 出图尺寸：合法值为 WIDTHxHEIGHT / 2k / 3k / 4k）

## 基础配置与存储

1. 配置：`SEEDREAM_API_KEY` / `SEEDREAM_BASE_URL` / `SEEDREAM_MODEL`，缺 Key 时报错
2. 存储：内存直存无临时文件；对外 URL 为 MinIO 预签名（偏长属正常），靠 `resource_id` 续签保证可看

# 难点讲解智能体（知识卡二期：加播客音频）

在一期知识卡图的同一条流水线上延伸，不新开 Agent、不新开路由。

## 整体思路

同一份卡原料，再出一段双人播客 MP3，和知识卡图一起进会话。只要音频，不要博客/对白文稿。图是主产物，音频是加分项。

## 核心执行流程

1. 仍先 `prepare_card`（必须先完成，后面两路共用原料）
2. 代码模板再拼一条播客话题（与绘图 prompt 同源，不二次 LLM）
3. Seedream 出图 与 播客出音频 **并行**；总耗时接近较慢的一路
4. 两份 bytes 都走 MinIO 永久存储；音频失败不阻断知识卡
5. 一条聊天消息挂 image + 可选 audio 段；payload 只标 `type=knowledge_card`
6. 返回在一期 data 上增加 `audio_resource_id` / `audio_url`（可空）

## 架构分工（沿用一期，只加客户端）

1. Agent：多一个 `build_podcast_topic`，仍不碰 IO
2. 播客客户端：对标 Seedream——输入话题，输出 MP3 bytes，不落本地、不保存脚本
3. Service：并行编排、软失败、落库、写附件段
4. 凭证：语音控制台 `PODCAST_TTS_APP_ID` / `PODCAST_TTS_ACCESS_KEY`（不是 RTC）

## 原则

1. 不新建独立播客服务、不本地落盘、不把火山临时音频链写入消息
2. 对外仍是 MinIO 预签名 + `resource_id` 续签
3. 卡原料保持短结构即可，出图和播客共用，不必为音频再抽一套字段

# 替换 msvcrt 文件锁

只做跨平台文件锁兼容修复，不改动业务逻辑、模型、缓存路径。

1. 移除代码中所有 msvcrt 导入及配套锁逻辑。
2. 使用 filelock.FileLock 重构 \_model_file_lock，保持“多进程互斥、不重复下载模型”语义不变。
3. 在 requirements.txt 锁定 filelock 版本。

# 生产环境安全加固 + 数据库稳定性修复：

1.开发环境保留接口文档，生产环境自动关闭 /docs、/redoc、openapi.json；

2.重构CORS跨域，抛弃硬编码域名，使用环境变量白名单，生产禁止空配置和*通配符，只限制前端Origin、请求方法保留*；

3.优化lifespan数据库写法，替换next(get_db())为SessionLocal手动管控连接

# 将现有单机内存限流升级为 Redis 集群统一固定窗口限流。

要求：1.从XFF右侧取真实IP，彻底防伪造；

2.实现登录用户按user_id限流、游客按真实IP限流；

3.用 Lua 脚本把「计数 +1（INCR）」和「设置过期时间（EXPIRE）」绑成一次原子操作：第一次创建限流 key 时立刻设过期；

4.Redis异常自动降级为本地内存限流，日志节流避免刷屏；

5.保留原有登录注册配额，新增AI聊天、任务启动、文件上传、工作流启动高危接口限流；

6.最后附上完整测试思路。

# 请阅读现有的后端代码，并优化日志打印和探活（按分层来做）。先读再改。

1. 清掉项目中多余的打印信息 print（scripts 入口可留）。
2. 禁止打印完整提示词、用户对话、简历原文。过程日志（RAG 分块、路由决策、OCR 逐页）直接删。
3. 必须补的日志：触发限流 warning；Redis 限流降级 warning（已有节流则保留）；5xx/未捕获异常 error 带堆栈。
4. 全局异常处理器只打 5xx。

【探活】6. /health/ready 分别检查 MySQL SELECT 1、Redis PING、MinIO （只查不创建桶）。任一失败返回 503，JSON 含 status=unhealthy 和 details。8
改完列出文件，说明怎么跑测试。

# 改造本仓库后端流程总控。先扫描项目：找出总控入口、现有工作流服务、以及聊天服务如何根据 agent_name/scene 加载提示词。只改总控层和对应单测，不改工作流内部和接口入参。

【总规则】

1. 两道门：先判断要不要走工作流；不要 → 立刻通用聊天。要走再决定开哪一条。
2. 用正向示例做语义相似度（已有 classify_intent）。
3. 点选的智能体只是偏好，不能硬绑定启动工作流。
4. 第一关：和允许的工作流正向示例比，不够像就聊天。
5. 第二关：最像选中项就开它；明显更像另一个且房间允许才覆盖；否则走普通AI 聊天功能。
6. 回落聊天时，工作流智能体不要带自己的系统提示词（agent_name/scene 传 None）；非工作流智能体仍用原提示词。


FastAPI 单机 Docker Compose 生产部署改造
一、技术栈
后端FastAPI+Uvicorn(Python3.12)、数据库MySQL8、缓存Redis7、向量库Qdrant、对象存储MinIO/兼容S3云OSS；Alembic数据库迁移、SSE流式接口、文件预签名URL服务；前端Vue3+Vite。
二、部署目标
Linux单机生产部署，执行单命令完成全服务启动：docker compose --env-file .env.production up -d --build。一次性拉起 Nginx、后端、MySQL、Redis、对象存储、Qdrant 全部服务。
网络规则：仅Nginx对外暴露80/443端口，其余所有服务仅容器内网互通。域名使用{{domain}}，SSL证书固定存放路径：/etc/nginx/ssl/{{domain}}.pem、/etc/nginx/ssl/{{domain}}.key。
三、核心硬性部署约束（必须严格遵守）
1. 数据持久化：统一使用Docker命名卷存储数据，禁止宿主机目录挂载，彻底规避文件UID权限报错。
2. 后端安全运行：后端容器禁止root启动，镜像构建时提前创建上传、模型缓存目录，并授权普通运行用户。
3. 进程配置：Uvicorn固定单进程启动 --workers 1，业务存在内存态数据，禁止多进程部署。
4. Nginx核心配置：/api/请求转发至后端backend:8000，自动剥离/api前缀；适配SSE流式接口，关闭缓冲、Gzip，开启HTTP1.1、长连接，延长超时时间。
5. 对象存储双链路：后端读写走内网存储地址，前端浏览器访问文件走公网预签名地址；为空则自动回退内网地址。强制指定存储region，自建MinIO固定us-east-1，杜绝预签名URL鉴权报错。
6. 文件访问适配：自建MinIO需Nginx反向代理匹配存储桶路径，同步透传Host请求头；云OSS直接返回官方域名，可配置301跳转。
7. 存储桶前置校验：自建MinIO通过临时容器自动创建存储桶，云OSS需手动提前建桶；桶不存在会导致服务健康检查503。
8. 数据库迁移规则：迁移命令独立执行 docker compose --env-file .env.production run --rm backend alembic upgrade head，不写入容器启动流程。
9. 密钥安全规范：通过.dockerignore屏蔽环境变量、虚拟环境、本地缓存文件，所有密钥仅通过环境变量注入，不打包进镜像。
10. 前端部署规则：前端打包环境变量 VITE_API_BASE_URL="/api" 解决跨域；打包产物放入服务器./frontend-dist，供Nginx只读挂载，后端不打包前端资源。
11. 命令统一规范：所有docker compose操作必须携带--env-file .env.production，统一适配配置变量插值和容器环境注入。
四、生产环境必填配置（.env.production）
缺失任意核心配置，后端启动失败，需完整配置：
- 基础环境：APP_ENV=production（关闭接口文档、开启生产跨域校验）、CORS_ORIGINS=https://{{domain}}（禁止全局放行）
- 数据库配置：完整MySQL连接地址、ROOT密码、业务库名、账号、密码
- 安全配置：JWT_SECRET（openssl随机生成32位密钥）
- 缓存配置：Redis地址、端口、库序号、连接密码
- 存储配置：MinIO/OSS内网地址、公网地址、密钥、桶名、HTTPS开关
- 向量库配置：Qdrant地址、固定端口6333
- 第三方配置：DeepSeek、火山、实时语音等AI服务密钥
五、交付输出内容
1. 完整部署文件：Dockerfile、.dockerignore、docker-compose.yml、nginx生产配置、.env示例配置
2. 最小代码改造：新增存储公网地址配置，优化预签名URL生成逻辑，支持自定义region
3. 配套文档：本地/服务器分步部署手册、运维常用命令、验收清单、报错排查方案
六、部署验收标准
1. 全服务启动正常，所有容器状态Up，数据库、缓存依赖健康校验通过
2. 服务健康接口/api/health/ready返回200，所有检测项正常
3. 文件上传、预签名URL访问、过期续签功能正常
4. SSE接口正常流式逐字输出，无断流、无缓存堆积
5. 容器重启、服务器重启后，业务数据持久化不丢失
七、常见故障排查范围
覆盖预签名URL403鉴权失败、SSE流式失效、服务503不可用、容器权限异常、数据库迁移失败、跨域报错等生产高频问题。