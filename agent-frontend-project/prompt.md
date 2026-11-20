# 项目初始化提示

初始化一个名为 `{{agent-frontend-project}}` 的新项目。

**项目配置:**

- **框架:** `{{Vue}}`
- **语言:** `{{TypeScript}}`
- **包管理器:** `{{npm}}`
- **UI 框架:** `{{Element Plus}}`
- **状态管理:** `{{pinia}}`
- **构建工具:** `{{Vite}}`

**操作指令:**

1.  创建项目目录。
2.  使用指定的框架和语言初始化项目。
3.  安装并配置所有必要的依赖项，包括 UI 框架。
4.  配置代码检查和格式化工具。
5.  确保项目可以成功构建和运行。

# 实现前端登录功能：

1. 引入 axios 并二次封装 axios（请求头带 token，401 自动刷新并重试，失败清理 token 并跳登录）。
2. 统一错误提示：全局捕获 axios 错误信息；
3. 调用接口文档中的登录注册接口，处理登录和注册逻辑。
4. 路由前置守卫拦截未登录：在路由守卫中检查 token，未登录则跳转到登录页。
5. 登录成功后，保存 token 到 localStorage。
6. 头部按钮支持退出登录：添加退出登录按钮，点击后清理 token 并跳转到登录页。

# 用户注册时，实现头像上传功能

1. 用户选择头像时， 只在本地预览 ，不上传。
2. 点击注册时，先用文本信息创建账号，成功后 自动登录 以获取 Token。
3. 登录成功后，再发起 已认证 的头像上传请求。”
4. “使用 Pinia 全局管理用户信息”

# 实现聊天页面会话管理，对话数据回显：

- 会话管理：支持会话列表分页（`GET /sessions`）、新建（`POST /sessions`）、编辑标题（`PUT /sessions/{session_id}`）、删除（`DELETE /sessions/{id}`，操作后刷新并切换会话）。
- 聊天信息：按会话ID分页获取消息（`GET /sessions/{session_id}/messages`），正文渲染 `request_text/response_text`，附件渲染 `request_segments/response_segments`（只含 `file/image/audio`，字段容错，结构为 `type/name/url/resource_id`）。
- 消息区：正文与附件分区显示，附件用独立组件（如 `MsgFile.vue`），图片失败显示占位图，音频失败有提示。
- 消息加载：上拉分页（距离顶部100px触发），loading锁防重入，增量追加，按 `created_at` 排序。
- 面试卡片：`status=1` 时显示卡片，点击调用 `GET /interviews/{interview_id}`，弹窗展示 `qa_object`。

全部需对接接口如下：

- `GET /sessions`
- `POST /sessions`
- `PUT /sessions/{session_id}`
- `DELETE /sessions/{id}`
- `GET /sessions/{session_id}/messages`
- `GET /interviews/{interview_id}`

# 请按“API层 + 复用逻辑层 + 页面层”实现 Vue 流式聊天：

目标：

- 使用 fetch 发送请求
- 收到实时数据流拼接文本

架构要求：

1. API层（streamChat.ts）：只负责请求与SSE解析
2. 复用逻辑层（useSessionStreamSender.ts）
3. 页面层（InterviewRoom.vue、StudyRoom.vue）：只处理会话UI与占位消息

# 请在前端 Vue 项目中开发通用型AI对话答案Markdown渲染美化方案，**独立封装 markdownUtil.ts 工具文件**，核心功能如下：

1. 基于MarkdownIt解析Markdown，兼容基础语法；
2. 集成Prism.js实现代码高亮，代码块带语言标识；
3. 美化表格，支持横向滚动、斑马纹、悬浮高亮；
4. 支持代码主题高亮显示；
5. 代码低耦合，可直接迁移至任意系统。

# 阅读 【ChatInput.vue】 和 【upload.ts】，

在聊天输入框的回形针按钮上接入文档上传：

- 弹出对话框，使用 el-upload（drag）支持点击 + 拖拽
- 对话框内含文件类型下拉框（简历/学习资料/通用文档），默认未选中
- 仅支持 pdf / docx / txt
- 用户选完文件 + 选完类型后点"提交"才调用 POST /upload/file
- 复用项目 axios 实例，不用 el-upload 内置 action
- TypeScript 严格类型，仅改这两个文件
  先给我修改方案，我确认后再改。

# 请在现有流式对话页面中增加“参考知识片段”展示功能。

后端会在 SSE done 事件和历史消息接口中返回 sources。

实现思路：

1. 保留现有流式 delta 渲染逻辑。
2. done 事件到达时，把 data.sources 保存到当前 AI 消息。
3. 历史消息中的 message.sources 也使用同一组件展示。
4. sources 为空时不展示。
5. sources 有数据时，在 AI 回答下方显示默认收起的折叠面板：
   “参考了 N 个知识片段”
6. 展开后展示 file_name、score 百分比、text。
7. 不把 sources 拼进 response_text。

8. 测试实时sources 展示
9. 测试历史消息sources回显
10. 测试闲聊短句跳过检索、不展示sources
11. 测试无关问题无RAG溯源
12. 长文本折叠交互

### 聊天问答接口改造，接入总控路由接口

- 接口：`POST /agent/tasks/start`
- 响应处理：SSE 沿用原事件；JSON 视为工作流启动，返回统一结果展。
- 输入框底部加智能体按钮（学习室：`quiz_generate_workflow`、`difficulty_learner`、`note_archiver`；面试间：`interview_host`、`interview_evaluator`、`difficulty_learner`、`note_archiver`），支持选中/取消。
- 发送消息升级为 `{ text, agentName }`，沿 `ChatInput → ChatWindow → 页面 → useSessionStreamSender → streamChat` 透传。
- JSON 响应刷新会话，SSE 不刷新；加 loading 提示；旧接口用注释保留。

---

### 学习测评工作流

- 类型：`SessionRecord`/`UiMessage` 增加 `request_id`、`response_payload`，历史映射给 assistant。
- 入口：assistant 消息满足 `requestId` 含 `quiz` 且 `responsePayload` 存在 → 展示“查看并填写测评题目”，首次渲染自动弹窗。
- 弹窗：独立组件，根据 `response_payload.quiz.questions` 渲染单选/多选/文本域，提交前校验必答题。
- 提交：取 `run_id`（从 `run_id` 或 `request_id` 冒号前半段），调用 `POST /learning-workflows/{run_id}/submit`，格式 `{ answers: [{ question_id, value }] }`。
- 提交时 loading“正在提交答案并生成评分...”，成功后刷新会话，原消息变为评分文本，入口消失。

请在现有 前端中，实现“确认面试背景后进入 RTC 语音面试”。

要求：

1. 不重做前置聊天流程，只改确认面试背景成功后的动作。
2. POST /interviews/confirm 成功后，读取 interview_id 和 voice。
3. voice 中包含 app_id、room_id、user_id、bot_id、rtc_token，RTC 参数必须以后端返回为准，不要写死。
4. 新增 VoiceInterviewPage，通过路由进入；interview_id 放 query，voice 放 history state，避免 rtc_token 出现在 URL。
5. 语音页负责 RTC 生命周期：自动入房、采集麦克风、发布音频、订阅 AI 音频、接收字幕、挂断释放资源。
6. 使用 @volcengine/rtc 的模块导入方式，不使用 window.VERTC。
7. 字幕通过 onRoomBinaryMessageReceived 接收，按 subv 二进制协议解析。
8. 根据 voice.user_id 判断“我”，根据 voice.bot_id 判断“AI”，不要写死 bot_id。
9. 将字幕解析、字幕合并、qa_object 构建抽到 utils，页面组件保持简洁。
10. 挂断时调用 POST /interviews/{interview_id}/voice/finish，提交 qa_object 和 interview_duration。
11. 保留必要注释和关键日志，不要重构无关代码。
12. 完成后通过 TypeScript 检查。

验收：

1. confirm 成功后能进入语音面试页。
2. 页面能自动入房并听到 AI 语音。
3. 页面能实时显示“我”和“AI”的字幕。
4. 挂断后能成功调用 finish 接口。
5. 面试详情中 status = 1、interview_duration > 0、qa_object 有内容。

# 请帮我改造笔记管理功能。

背景：
如果没有笔记页面，请创建笔记页面，并将wantedor富文本编辑器嵌入进去，显示出富文本编辑器，

# 安装wangeditor富编辑器命令

npm i @wangeditor/editor @wangeditor/editor-for-vue@next -S
当前笔记页复用了会话管理逻辑，通过 session_id 和会话消息生成笔记。但后端已经提供独立的 /notes 接口，所以前端需要改成真正的 note_id 驱动。

改造目标：

1. 笔记页不再使用 session_id 管理笔记。
2. 笔记列表、详情、新建、保存、删除都走 /notes 接口。
3. 前端状态命名要改成笔记语义，例如 noteList、activeNoteId、activeNote。
4. 后端详情和创建接口返回结构是 data.note，前端要正确取 data.note。
5. 后端返回的 note.content 可能是 Markdown，需要用项目已有 markdown-it 工具转成 HTML 后给富文本编辑器展示。
6. 如果 note.content 已经是 HTML，不要重复转换。
7. 用户修改标题或正文后，使用防抖自动保存。
8. 切换笔记前，如果当前笔记有变动，先静默保存，再切换。
9. 如果当前笔记没有变动，直接切换，不要弹“未保存更改”。
10. 保留手动保存按钮。
11. 删除当前笔记后自动选中下一篇；没有下一篇时显示空状态。
12. 笔记标题输入框需要居中显示。

实现思路：

1. 新增 src/types/note.ts，定义笔记相关类型。
2. 新增 src/api/notes.ts，封装 listNotes、getNote、createNote、updateNote、deleteNote。
3. 改造 NotebookRoom.vue，把会话接口和 session 状态替换成 notes 接口和 note 状态。
4. 改造 NotebookEditor.vue，支持 saving 状态、save 事件、标题居中，并避免初始化内容误触发更新。
5. 如需复用侧边栏，允许 SideBar 支持自定义文案，例如“新建笔记 / 笔记列表”。

# 面试主考官智能体做阶段面试背景确认功能。

整体思路：用户发送面试请求，后端返回待确认JSON，不直接流式输出；前端捕获该特殊任务，弹出可编辑弹窗，用户修改确认后调用新接口正式创建面试；其它智能体保持原有流式逻辑。

修改4处：

1. `types/chat.ts`：定义4个TS类型：面试背景、待确认数据、提交payload、接口返回体，包含岗位、年限、技能、run_id、session_id等对应字段。
2. `api/chat.ts`：新增`confirmInterview`函数，POST `/interviews/confirm`，传入确认payload，返回面试响应。
3. `useSessionStreamSender.ts`：增加`onTaskResult`回调；收到JSON任务后执行回调，返回true则跳过原有后置同步逻辑。
4. `InterviewRoom.vue`：

- 维护弹窗显隐、表单状态；
- onTaskResult判断为面试考官+待确认状态，回填表单、打开弹窗，返回true拦截默认逻辑；
- el‑dialog + el‑form实现编辑弹窗；
- 确认按钮调用confirmInterview接口，成功关闭弹窗、提示、刷新聊天；取消仅关闭弹窗。

约束：仅面试主考官触发弹窗，其余智能体不受影响。
测试：正常提交、取消关闭、其他智能体回归原有流式。

# 后端难点讲解已完成：请求带 agent_name=difficulty_learner，返回 JSON 而不是 SSE。

约定：

- data.type = knowledge_card，含 title、预签名 image_url，以及可空的 audio_url
- 会话消息 payload.type = knowledge_card；segments 里有 image，可能有 audio；url 靠 resource_id 续签
- 整单约 1～3 分钟；没音频时知识卡仍要能展示

要做：

- loading 提示生成知识卡和播客、需等待
- 助手气泡用独立知识卡组件：标题 + el-image（contain、可预览、preview-teleported）+ audio 播放器
- 接口返回后先渲染，再刷新历史；学习室和面试间都能用

## 你先了解我的项目，了解清楚后我要要帮我生成一份用户测试该项目功能点的分类清单，一个 HTML 文件，这份清单需要可以进行更删改查，动态渲染数据，需要新建一个 js 文件，专门用来存储清单数据，操作后也需要将新的数据更新到这个 js 文件中，持久化存储；

【测试用例管理页面生成】

## 📋 项目信息

- **项目路径**：`agent-frontend-project/src`

## 🔍 第一步：代码审查

先查看以下文件了解项目功能：

- `agent-frontend-project/src/router/index.ts` - 路由结构
- `agent-frontend-project/src/views/*.vue`
- `agent-frontend-project/src/components/*.vue` - 组件功能
- `agent-frontend-project/src/api/*.ts` - API 接口

## 🎯 第二步：生成测试用例页面

### 核心功能

1. **数据存储**：使用 `localStorage`，2 秒防抖自动保存
2. **分类管理**：新增/删除分类，名称可编辑，使用折叠面板展示（默认折叠）
3. **用例管理**：
    - 新增/删除用例
    - 复选框标记完成状态（完成时文本添加删除线）
    - 优先级标识：P0/P1/P2/P3，不同背景色区分
    - 标题和描述输入框可编辑

### 布局要求

- **第一行**：复选框 | 优先级标识 | 标题输入框 | 删除按钮
- **第二行**：描述输入框（全宽）
- 所有元素在测试用例卡片内

### 其他要求

- 统计信息：分类总数、用例总数、已完成、完成率
- UI：紫色渐变背景，卡片式布局，大号字体
- 保存数据：保存后下载新的测试用例数据文件

# 改学习室出题测评弹窗：只在本轮题目刚生成完时自动打开一次。

思路：

仅在初次生成测评（生成运行 ID）时，出题弹窗才自动开启；其余拉取出题内容场景，均不自动打开弹窗。以运行 ID作为标识，通过比对当前运行 ID 判断是否为初次生成，非初次则弹窗默认关闭。

核心参数：run_id（出题结果和消息载荷里都有）；

核心组件：

- StudyRoom.vue：出题成功时写入 run_id 标记，再照常刷新消息
- LearningQuizDialog.vue：默认关闭；当前题目 run_id 对上标记才打开一次，然后清空
- 用 provide/inject 传跨组件传递 run_id 标记

手动打开按钮、提交答案、后端接口都不动。
