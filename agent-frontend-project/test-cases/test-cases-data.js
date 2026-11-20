/**
 * 学面通AI 用户测试用例数据
 *
 * 本文件由测试用例管理页读写：
 * 1. 页面启动时读取 window.TEST_CASE_DATA 作为初始清单
 * 2. 编辑后会防抖写入 localStorage
 * 3. 点击「保存并下载」会导出一份同名 JS，用下载文件覆盖本文件即可持久化
 */
window.TEST_CASE_DATA = {
  version: 1,
  updatedAt: '2026-09-20T01:14:00.000Z',
  categories: [
    {
      id: 'cat-auth',
      name: '登录与注册',
      collapsed: true,
      cases: [
        {
          id: 'tc-auth-01',
          title: '打开登录页展示品牌与登录/注册 Tab',
          description:
            '访问 /login，应看到「学面通AI」品牌、默认头像占位、登录/注册切换，以及用户名、密码输入框和提交按钮。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-auth-02',
          title: '使用合法用户名密码登录成功并跳转面试间',
          description:
            '输入已注册账号，点击登录。成功后提示「登录成功」，默认跳转到 /interview-room；若 URL 带 redirect 参数，则跳转到该来源页。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-auth-03',
          title: '空用户名或空密码无法提交',
          description:
            '不填账号或密码直接点击登录，表单校验提示「请输入用户名或邮箱」「请输入密码」，不发起请求。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-auth-04',
          title: '账号格式校验：用户名或邮箱',
          description:
            '账号需为 3-20 位字母数字下划线，或合法邮箱。输入非法字符串失焦后提示「请输入正确的用户名或邮箱格式」。',
          priority: 'P1',
          done: false,
        },
        {
          id: 'tc-auth-05',
          title: '密码强度校验：字母+数字，8-72 位',
          description:
            '密码需同时包含字母和数字，长度 8-72。纯字母、纯数字或过短密码应提示「密码需包含字母和数字，长度 8-72 位」。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-auth-06',
          title: '错误密码登录失败并展示后端错误信息',
          description:
            '使用错误密码登录，页面应展示接口返回的错误文案（或「请求失败，请稍后再试」），停留在登录页，不写入 token。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-auth-07',
          title: '切换到注册 Tab 显示确认密码与头像上传',
          description:
            '点击「注册」后出现确认密码框，头像区域可点击上传；切回登录后确认密码与头像预览应被清空。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-auth-08',
          title: '注册时两次密码不一致拦截',
          description:
            '注册页输入不一致的确认密码，提交时提示「两次输入的密码不一致」，不调用注册接口。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-auth-09',
          title: '注册成功后自动登录并进入系统',
          description:
            '填写合法用户名/密码/确认密码后注册。应先提示注册成功，再自动登录，拉取用户信息，并跳转到面试间或 redirect 来源。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-auth-10',
          title: '注册时上传 JPG/PNG/GIF 头像并生效',
          description:
            '注册流程中选择不超过 10MB 的 jpg/png/gif 头像，注册登录后顶部应展示该头像。',
          priority: 'P1',
          done: false,
        },
        {
          id: 'tc-auth-11',
          title: '非法头像格式与超大文件被拦截',
          description:
            '选择非 JPG/PNG/GIF 文件应提示「头像必须是 JPG, PNG, 或 GIF 格式!」；超过 10MB 应提示「头像大小不能超过 10MB!」。登录 Tab 下头像上传应禁用。',
          priority: 'P1',
          done: false,
        },
        {
          id: 'tc-auth-12',
          title: '重复提交时按钮 loading，防止连点',
          description:
            '登录/注册请求进行中，提交按钮进入 loading，再次点击不应重复发请求。',
          priority: 'P2',
          done: false,
        },
      ],
    },
    {
      id: 'cat-guard',
      name: '鉴权、Token 与路由守卫',
      collapsed: true,
      cases: [
        {
          id: 'tc-guard-01',
          title: '未登录访问业务页被重定向到登录页',
          description:
            '清除 localStorage 后访问 /interview-room、/study-room、/notebook、/voice-interview，应跳转到 /login?redirect=原路径。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-guard-02',
          title: '登录页本身不触发守卫循环',
          description: '未登录直接打开 /login 可正常停留，不会反复重定向。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-guard-03',
          title: '根路径 / 重定向到面试间',
          description: '已登录访问 /，应进入 /interview-room。',
          priority: 'P1',
          done: false,
        },
        {
          id: 'tc-guard-04',
          title: '登录成功写入 access_token 与 refresh_token',
          description:
            '登录后 localStorage 应存在 access_token、refresh_token；后续接口请求头带 Authorization: Bearer <token>。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-guard-05',
          title: 'access_token 过期后自动 refresh 并重放请求',
          description:
            '模拟业务接口返回 401，前端应调用 /auth/refresh，刷新成功后用新 token 重放原请求，页面不强制退出。',
          priority: 'P1',
          done: false,
        },
        {
          id: 'tc-guard-06',
          title: 'refresh 失败清理登录态并回到登录页',
          description:
            'refresh_token 缺失或刷新接口失败时，应清除本地 token，跳转到 /login。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-guard-07',
          title: '退出登录清除 token 并回到登录页',
          description:
            '点击顶部头像下拉「退出登录」，localStorage 中 token 被清除，页面跳转 /login，再次访问业务页需重新登录。',
          priority: 'P0',
          done: false,
        },
      ],
    },
    {
      id: 'cat-nav',
      name: '全局导航与用户信息',
      collapsed: true,
      cases: [
        {
          id: 'tc-nav-01',
          title: '顶部展示学习室 / 面试间 / 笔记本三个入口',
          description:
            '登录后在学习室、面试间、笔记本页顶部都能看到三个导航按钮，当前页对应按钮为激活态。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-nav-02',
          title: '点击导航可在三个主页面间切换',
          description:
            '点击「学习室」进入 /study-room，「面试间」进入 /interview-room，「笔记本」进入 /notebook，URL 与高亮同步。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-nav-03',
          title: '顶部展示当前用户头像与用户名',
          description:
            '登录后顶部右侧显示用户头像（无头像则空 Avatar）和用户名。刷新页面后用户信息仍能正确回显。',
          priority: 'P1',
          done: false,
        },
        {
          id: 'tc-nav-04',
          title: '语音面试页不走顶部三 Tab 布局',
          description:
            '进入 /voice-interview 后是独立语音面试页（标题、连接状态、字幕、挂断），没有学习室/面试间/笔记本导航。',
          priority: 'P2',
          done: false,
        },
      ],
    },
    {
      id: 'cat-study-session',
      name: '学习室 · 会话管理',
      collapsed: true,
      cases: [
        {
          id: 'tc-study-s01',
          title: '进入学习室加载历史会话列表',
          description:
            '打开 /study-room，左侧显示「新建会话」和「历史会话」。有数据时应列出学习会话（session_model=0），默认选中第一条并加载消息。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-study-s02',
          title: '新建学习会话并自动切换',
          description:
            '点击「新建会话」，输入非空标题确认。新会话出现在列表顶部并自动选中，右侧消息区切换到该会话（可为空）。取消输入不创建。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-study-s03',
          title: '空标题无法创建会话',
          description: '新建会话弹窗标题为空时提示「标题不能为空」，不调用创建接口。',
          priority: 'P1',
          done: false,
        },
        {
          id: 'tc-study-s04',
          title: '点击会话切换并加载对应消息',
          description:
            '点击另一条历史会话，当前高亮切换；右侧展示该会话消息。重复点击当前会话不应重复请求。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-study-s05',
          title: '编辑会话标题并回写列表',
          description:
            '点击会话旁编辑图标，修改标题后保存。列表标题立即更新并提示「会话标题已更新」。取消不改动。',
          priority: 'P1',
          done: false,
        },
        {
          id: 'tc-study-s06',
          title: '删除会话需二次确认',
          description:
            '点击删除图标弹出确认框。确认后该会话从列表消失并提示「会话已删除」；取消则保留。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-study-s07',
          title: '删除当前会话后自动切到下一条',
          description:
            '删除正在查看的会话后，应自动选中列表剩余第一条并加载其消息；若已无会话，消息区为空且输入框禁用。',
          priority: 'P1',
          done: false,
        },
        {
          id: 'tc-study-s08',
          title: '学习室会话与面试间会话相互隔离',
          description:
            '在学习室新建的会话不应出现在面试间侧边栏，反之亦然。',
          priority: 'P0',
          done: false,
        },
      ],
    },
    {
      id: 'cat-study-chat',
      name: '学习室 · 对话与智能体',
      collapsed: true,
      cases: [
        {
          id: 'tc-study-c01',
          title: '无激活会话时无法发送消息',
          description: '没有选中会话时输入区禁用，不能发送。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-study-c02',
          title: '发送文本后用户气泡立即出现，助手流式输出',
          description:
            '输入问题后点击发送或按 Enter。用户消息立刻出现在右侧；助手消息以打字机效果增量出现。发送后输入框清空。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-study-c03',
          title: 'Shift+Enter 换行，Enter 发送',
          description: 'Shift+Enter 在输入框换行不发送；单独 Enter 发送。空内容发送按钮禁用。',
          priority: 'P1',
          done: false,
        },
        {
          id: 'tc-study-c04',
          title: '发送中禁用输入，避免并发流',
          description: '消息发送/流式输出期间输入框和发送按钮禁用；完成后恢复。',
          priority: 'P1',
          done: false,
        },
        {
          id: 'tc-study-c05',
          title: '学习室智能体选项可切换且会记住选择',
          description:
            '输入区应有「出题评测」「难点讲解」「笔记归档」。点击选中高亮，再点取消。刷新或重进学习室后，上次选择应通过 sessionStorage 恢复。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-study-c06',
          title: '出题评测：生成测评题目并可填写提交',
          description:
            '选中「出题评测」发送学习主题。等待「正在生成学习测评题目」后，助手消息出现「查看并填写测评题目」。打开弹窗可见单选/多选/主观题，必答题未完成时提示「请先完成所有必答题」。提交成功提示「答案提交成功，评分已生成」，并刷新消息看到评分结果。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-study-c07',
          title: '测评弹窗可稍后填写，提交中不可关闭',
          description:
            '点击「稍后填写」关闭弹窗，入口按钮仍可再次打开。提交评分过程中弹窗不可点遮罩关闭。',
          priority: 'P2',
          done: false,
        },
        {
          id: 'tc-study-c08',
          title: '难点讲解：生成知识卡图片和播客音频',
          description:
            '选中「难点讲解」提问。等待约 1～3 分钟后，助手消息展示知识卡标题、图片（可预览）和播客音频播放器。图片/音频失败时应看到「暂不可用」提示。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-study-c09',
          title: '笔记归档：将内容归档到笔记本',
          description:
            '选中「笔记归档」发送需要整理的内容。归档成功后可到笔记本页找到对应笔记。',
          priority: 'P1',
          done: false,
        },
        {
          id: 'tc-study-c10',
          title: '普通对话可展示 Markdown 与知识来源',
          description:
            '不选智能体直接提问。助手回复支持 Markdown 渲染；若有 sources，应展示来源列表、相关度百分比，长文本可展开/收起。',
          priority: 'P1',
          done: false,
        },
        {
          id: 'tc-study-c11',
          title: '消息列表上拉加载更多且不跳动',
          description:
            '历史消息超过一页时，滚动到顶部约 100px 内触发「正在加载更多消息...」。旧消息插入后滚动位置应补偿，不应猛跳到底部。',
          priority: 'P2',
          done: false,
        },
        {
          id: 'tc-study-c12',
          title: '切换会话时中断旧的流式输出',
          description:
            '发送消息后立刻切换到另一个会话，旧流不应继续写入新会话的消息列表。',
          priority: 'P1',
          done: false,
        },
      ],
    },
    {
      id: 'cat-interview',
      name: '面试间 · 会话与面试流程',
      collapsed: true,
      cases: [
        {
          id: 'tc-iv-01',
          title: '进入面试间加载面试会话列表',
          description:
            '打开 /interview-room，左侧加载面试会话（session_model=1），默认选中第一条并展示历史消息。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-iv-02',
          title: '新建 / 编辑 / 删除面试会话',
          description:
            '面试间支持新建会话（默认标题「新会话」）、编辑标题、删除并确认。行为与学习室一致，数据互不影响。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-iv-03',
          title: '面试间智能体选项正确',
          description:
            '输入区应展示「面试主考官智能体」「面试评测」「难点讲解」「笔记归档」，选择会写入 interview-room:selected-agent。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-iv-04',
          title: '面试主考官生成背景确认弹窗',
          description:
            '选中「面试主考官智能体」并发送面试意向。等待生成后弹出「确认面试背景」，预填目标岗位、级别、工作年限、目标技能、项目经验、薄弱点、开场问题，均可编辑。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-iv-05',
          title: '取消确认不创建面试、不跳转语音页',
          description:
            '在确认弹窗点击取消，弹窗关闭，停留在面试间，不进入语音面试。',
          priority: 'P1',
          done: false,
        },
        {
          id: 'tc-iv-06',
          title: '确认背景后进入语音面试且 token 不出现在 URL',
          description:
            '点击「确认并开始语音面试」成功后提示「面试创建成功，正在进入语音面试」，跳转到 /voice-interview?interview_id=数字。rtc_token 等敏感参数不应出现在地址栏。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-iv-07',
          title: '确认提交中防止重复创建',
          description:
            '点击确认后按钮 loading，遮罩和 ESC 不可关闭；连点不应重复创建面试。',
          priority: 'P1',
          done: false,
        },
        {
          id: 'tc-iv-08',
          title: '面试评测智能体可对面试内容给出评价',
          description:
            '选中「面试评测」发送评测请求，助手应返回评测结果（可结合已结束的面试记录）。',
          priority: 'P1',
          done: false,
        },
        {
          id: 'tc-iv-09',
          title: 'status=1 的面试卡片可打开详情弹窗',
          description:
            '历史消息中若助手消息带面试卡片，点击后弹出「面试记录详情」，展示 Q/A 列表；加载中显示「正在加载面试记录...」。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-iv-10',
          title: '面试间难点讲解与笔记归档可用',
          description:
            '在面试间使用「难点讲解」应出现知识卡+播客；「笔记归档」可将内容写入笔记本。',
          priority: 'P1',
          done: false,
        },
        {
          id: 'tc-iv-11',
          title: '流式对话、分页与会话切换在面试间同样生效',
          description:
            'Enter 发送、流式打字、来源展示、上拉加载更多、切换会话停流，行为与学习室一致。',
          priority: 'P1',
          done: false,
        },
      ],
    },
    {
      id: 'cat-voice',
      name: '语音面试',
      collapsed: true,
      cases: [
        {
          id: 'tc-voice-01',
          title: '缺少面试参数时提示错误，不入房',
          description:
            '直接访问 /voice-interview（无 interview_id 或 history.state.voice）应提示「缺少语音面试参数」，状态为连接错误。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-voice-02',
          title: '确认面试后自动入房并连接成功',
          description:
            '从面试间确认进入语音页后，状态经历「连接中」到「已连接，可以说话」。浏览器应请求麦克风权限。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-voice-03',
          title: '能听到 AI 欢迎语/追问，本地语音可被采集',
          description:
            '连接成功后应能听到 AI 音频；对着麦克风说话，本地音频被发布到房间。拒绝麦克风权限时应进入错误态。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-voice-04',
          title: '实时字幕按角色展示且自动滚动',
          description:
            '对话过程中字幕区出现「我 / AI」气泡，同一条字幕多次更新不重复堆叠。新字幕到达时列表自动滚到底部。无字幕时显示「等待字幕消息...」。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-voice-05',
          title: '挂断提交问答与时长并返回面试间',
          description:
            '点击「挂断」后提交 qa_object 与面试时长，提示「语音面试已结束」，释放麦克风并跳回 /interview-room。挂断过程中按钮 loading。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-voice-06',
          title: '离开页面释放 RTC 资源',
          description:
            '未点挂断直接关闭/离开语音页，应停止采集、离开房间、销毁引擎，麦克风指示灯熄灭。',
          priority: 'P1',
          done: false,
        },
        {
          id: 'tc-voice-07',
          title: '页面展示房间/用户/Bot 元信息',
          description: '页脚展示房间 ID、用户 ID、AI Bot ID，便于排查连麦问题。',
          priority: 'P3',
          done: false,
        },
        {
          id: 'tc-voice-08',
          title: '结束后可在面试间打开面试详情看到问答',
          description:
            '语音面试挂断返回后，对应会话中应能打开面试记录详情，看到本次问答整理结果。',
          priority: 'P1',
          done: false,
        },
      ],
    },
    {
      id: 'cat-note',
      name: '笔记本',
      collapsed: true,
      cases: [
        {
          id: 'tc-note-01',
          title: '进入笔记本加载笔记列表并打开第一篇',
          description:
            '打开 /notebook，左侧为「新建笔记」和「笔记列表」。有笔记时默认打开第一篇；无笔记时右侧展示占位文案「请新建或选择一篇笔记...」。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-note-02',
          title: '新建笔记并进入编辑',
          description:
            '点击新建笔记，输入非空标题。创建成功提示「笔记已创建」，列表插入该笔记并自动选中，编辑器可输入内容。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-note-03',
          title: '切换笔记前自动保存当前篇',
          description:
            '修改当前笔记后立刻点击另一篇。切换前应先静默保存当前篇，再加载目标笔记，内容不丢失。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-note-04',
          title: '标题与正文可编辑，停顿后自动保存',
          description:
            '修改标题或富文本内容后停止输入约 3 秒，应静默保存（不弹成功提示）。列表中的标题同步更新。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-note-05',
          title: '手动点击保存笔记',
          description:
            '有未保存改动时点击「保存笔记」，成功提示「笔记已保存」；标题为空时提示「笔记标题不能为空」。无改动时不重复保存。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-note-06',
          title: '侧边栏编辑笔记标题',
          description:
            '点击笔记旁编辑图标修改标题，保存后列表与编辑器标题一致，提示「笔记标题已更新」。',
          priority: 'P1',
          done: false,
        },
        {
          id: 'tc-note-07',
          title: '删除笔记需确认，删除当前篇后切到下一篇',
          description:
            '删除笔记弹出确认。删除当前篇后自动打开列表下一篇；删光后回到空占位。取消删除不生效。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-note-08',
          title: '富文本工具栏可用（不含全屏）',
          description:
            '编辑器含 wangEditor 工具栏，可加粗、列表、链接等；不应出现全屏按钮。历史 Markdown 笔记应转成 HTML 再编辑。',
          priority: 'P1',
          done: false,
        },
        {
          id: 'tc-note-09',
          title: '切换笔记后撤销栈清空，不能撤回到上一篇',
          description:
            '编辑笔记 A 后切换到笔记 B，在 B 中撤销不应还原出 A 的内容。',
          priority: 'P2',
          done: false,
        },
        {
          id: 'tc-note-10',
          title: '刷新后笔记内容保持',
          description: '保存后刷新 /notebook，刚才的标题和正文应仍在。',
          priority: 'P0',
          done: false,
        },
      ],
    },
    {
      id: 'cat-upload',
      name: '文件上传',
      collapsed: true,
      cases: [
        {
          id: 'tc-up-01',
          title: '聊天输入区可打开文档上传弹窗',
          description:
            '点击输入区回形针按钮，弹出上传对话框，可选择文件和文档分类（简历 / 学习资料 / 通用文档）。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-up-02',
          title: '仅支持 PDF / Word / TXT，一次一个文件',
          description:
            '选择 pdf/docx/txt 可通过；其他类型提示「仅支持 PDF / Word / TXT 文件」。一次仅允许一个文件，超出提示「一次仅支持上传一个文件」。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-up-03',
          title: '未选分类或未选文件时不能提交',
          description: '必须同时选择文件和分类后提交按钮才可用。',
          priority: 'P1',
          done: false,
        },
        {
          id: 'tc-up-04',
          title: '上传成功或命中去重都有明确提示',
          description:
            '新文件提示「文件上传成功」；已存在文件提示「文件已存在，已复用」。成功后弹窗关闭并清空选择。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-up-05',
          title: '上传失败展示错误信息',
          description: '接口失败时应提示具体错误或「上传失败，请稍后重试」，弹窗保持以便重试。',
          priority: 'P1',
          done: false,
        },
        {
          id: 'tc-up-06',
          title: '不同分类上传后可被对应场景检索/使用',
          description:
            '分别上传简历、学习资料、通用文档。后续面试/学习提问时，相关文档应能作为知识来源出现在回复的 sources 中。',
          priority: 'P1',
          done: false,
        },
      ],
    },
    {
      id: 'cat-message',
      name: '消息展示与附件渲染',
      collapsed: true,
      cases: [
        {
          id: 'tc-msg-01',
          title: '用户与助手消息左右分栏、头像不同',
          description: '用户消息与助手消息角色样式区分明确，助手内容按 Markdown 渲染。',
          priority: 'P1',
          done: false,
        },
        {
          id: 'tc-msg-02',
          title: '消息中的文件/图片/音频附件可打开或播放',
          description:
            '若消息 segments 含 file/image/audio：文件可新开链接，图片可预览，音频有 controls。链接缺失或加载失败有占位/提示。',
          priority: 'P1',
          done: false,
        },
        {
          id: 'tc-msg-03',
          title: '知识卡走独立卡片而不是普通附件列表',
          description:
            '难点讲解结果应显示「知识卡」标签、标题、图片和播客讲解，不与普通 MsgFile 列表混排。',
          priority: 'P1',
          done: false,
        },
        {
          id: 'tc-msg-04',
          title: 'HTTP 业务错误有统一提示',
          description:
            '分别制造 400/403/404/409/422/500，页面应出现对应中文提示（请求参数错误、没有访问权限等），而不是静默失败。',
          priority: 'P2',
          done: false,
        },
      ],
    },
    {
      id: 'cat-edge',
      name: '异常、边界与体验',
      collapsed: true,
      cases: [
        {
          id: 'tc-edge-01',
          title: '刷新页面保持登录且回到当前路由',
          description:
            '在学习室/面试间/笔记本刷新，仍保持登录，停留在当前 URL，会话/笔记列表重新加载。',
          priority: 'P0',
          done: false,
        },
        {
          id: 'tc-edge-02',
          title: '后端不可用时发送消息有错误提示',
          description: '停止后端后发送消息，应提示错误信息，页面不白屏。',
          priority: 'P1',
          done: false,
        },
        {
          id: 'tc-edge-03',
          title: '超长文本输入与超长回复可滚动查看',
          description:
            '输入很长一段文字可发送；助手很长回复在消息列表内滚动，不撑破布局。笔记本超长内容同样可滚动。',
          priority: 'P2',
          done: false,
        },
        {
          id: 'tc-edge-04',
          title: '窄屏下主布局仍可使用',
          description:
            '将窗口缩到约 1280px 以下，顶部导航、侧边栏、聊天/编辑区不应严重重叠；登录卡片在小屏有自适应宽度。',
          priority: 'P2',
          done: false,
        },
        {
          id: 'tc-edge-05',
          title: '智能体选择在学习室与面试间互不影响',
          description:
            '学习室选中「出题评测」后切到面试间，面试间不应错误选中该智能体（存储 key 分离）。',
          priority: 'P2',
          done: false,
        },
        {
          id: 'tc-edge-06',
          title: '重复用户名注册失败有提示',
          description: '使用已存在用户名注册，应展示后端冲突/失败信息，不进入登录成功态。',
          priority: 'P1',
          done: false,
        },
        {
          id: 'tc-edge-07',
          title: '登录态下访问 /login 可再次提交，不因守卫死循环',
          description:
            '已登录访问 /login 仍能看到登录页（守卫放行登录路径）。按产品预期验证：可重新登录或自行跳转。',
          priority: 'P3',
          done: false,
        },
      ],
    },
  ],
};
