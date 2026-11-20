<script setup lang="ts">
import { computed, ref } from 'vue'
import { ChatDotRound, UserFilled } from '@element-plus/icons-vue'
import KnowledgeCardBlock from './KnowledgeCardBlock.vue'
import LearningQuizDialog from './LearningQuizDialog.vue'
import MsgFile from './MsgFile.vue'
import { renderMarkdownCached } from '@/utils/markdownUtil'
import { isKnowledgeCard, type UiMessage } from '@/types/chat'

const props = defineProps<{
    message: UiMessage
}>()

const emit = defineEmits<{
    openInterview: [interviewId: number]
    quizSubmitted: []
}>()

const markdownHtml = computed(() => {
    if (props.message.role !== 'assistant') return ''
    // cacheKey 用 message.id，避免旧消息重复解析
    return renderMarkdownCached(props.message.text, props.message.id)
})

// 直接展示后端返回的来源顺序与数量。
const displaySources = computed(() => props.message.sources ?? [])
const isLearningQuiz = computed(
    () =>
        props.message.role === 'assistant' &&
        props.message.requestId?.includes('quiz') &&
        !!props.message.responsePayload,
)
const isKnowledgeCardMessage = computed(
    () => props.message.role === 'assistant' && isKnowledgeCard(props.message.responsePayload),
)
const knowledgeCardTitle = computed(() => {
    const payload = props.message.responsePayload
    const title = payload && typeof payload.title === 'string' ? payload.title : ''
    return title || props.message.text || '知识卡'
})
const fileSegments = computed(() =>
    isKnowledgeCardMessage.value ? [] : props.message.segments,
)

// 将 0~1 的相关度分数转换为百分比展示。
const formatScore = (score: number) => `${Math.round(score * 100)}%`

const expandedSourceKeys = ref<Set<string>>(new Set())

// 为每条来源生成本组件内唯一 key，用于渲染和展开状态记录。
const sourceViewKey = (idx: number) => `${props.message.id}-source-${idx}`

// 文本较长时默认折叠，避免来源面板占用过多空间。
const isLongText = (text?: string) => (text?.length ?? 0) > 160

// 判断当前来源正文是否已展开。
const isSourceTextExpanded = (idx: number) => expandedSourceKeys.value.has(sourceViewKey(idx))

// 切换单条来源正文的展开/收起状态。
const toggleSourceText = (idx: number) => {
    const next = new Set(expandedSourceKeys.value)
    const key = sourceViewKey(idx)
    if (next.has(key)) {
        next.delete(key)
    } else {
        next.add(key)
    }
    expandedSourceKeys.value = next
}
</script>

<template>
    <div class="message-row" :class="`message-row--${message.role}`">
        <!-- 头像 -->
        <div class="avatar" :class="`avatar--${message.role}`">
            <el-icon>
                <ChatDotRound v-if="message.role === 'assistant'" />
                <UserFilled v-else />
            </el-icon>
        </div>
        <div class="message-main">
            <!-- 消息气泡 -->
            <div class="bubble" :class="`bubble--${message.role}`">
                <!-- 知识卡：图片 + 播客音频，不再走通用附件/Markdown -->
                <KnowledgeCardBlock
                    v-if="isKnowledgeCardMessage"
                    :title="knowledgeCardTitle"
                    :segments="message.segments" />
                <!-- AI 回复：使用 Markdown 渲染 -->
                <div
                    v-else-if="message.role === 'assistant'"
                    class="markdown-body"
                    v-html="markdownHtml" />
                <!-- 用户提问：纯文本显示 -->
                <p v-else class="text">{{ message.text }}</p>
                <!-- 附件渲染 -->
                <MsgFile
                    v-for="(segment, idx) in fileSegments"
                    :key="`${message.id}-${idx}`"
                    :segment="segment" />
                <!-- 参考知识片段：仅由 done.sources 决定是否展示 -->
                <details
                    v-if="message.role === 'assistant' && displaySources.length"
                    class="source-collapse">
                    <summary class="source-summary">
                        参考了 {{ displaySources.length }} 个知识片段
                    </summary>
                    <div class="source-list">
                        <div
                            v-for="(source, idx) in displaySources"
                            :key="sourceViewKey(idx)"
                            class="source-item">
                            <div class="source-meta">
                                <span class="source-file">📄 {{ source.file_name }}</span>
                                <span class="source-score"
                                    >相关度 {{ formatScore(source.score) }}</span
                                >
                            </div>
                            <p
                                v-if="source.text"
                                class="source-text"
                                :class="{
                                    'source-text--clamped':
                                        isLongText(source.text) && !isSourceTextExpanded(idx),
                                }">
                                {{ source.text }}
                            </p>
                            <button
                                v-if="isLongText(source.text)"
                                type="button"
                                class="source-toggle"
                                @click="toggleSourceText(idx)">
                                {{ isSourceTextExpanded(idx) ? '收起' : '展开全文' }}
                            </button>
                        </div>
                    </div>
                </details>
                <!-- 面试记录卡片入口 -->
                <button
                    v-if="
                        message.status === 1 && message.interviewId && message.role === 'assistant'
                    "
                    type="button"
                    class="interview-card"
                    @click="emit('openInterview', message.interviewId)">
                    查看面试记录详情
                </button>
                <LearningQuizDialog
                    v-if="isLearningQuiz"
                    :message="message"
                    @submitted="emit('quizSubmitted')" />
            </div>
            <!-- 时间戳 -->
            <p class="time">
                {{
                    new Date(message.createdAt * 1000).toLocaleTimeString('zh-CN', {
                        hour12: false,
                    })
                }}
            </p>
        </div>
    </div>
</template>

<!-- scoped: 仅作用于本组件的基础样式 -->
<style scoped lang="scss">
.message-row {
    display: flex;
    gap: 14px;
    margin-bottom: 20px;
    width: min(760px, 100%);
}

.avatar {
    width: 36px;
    height: 36px;
    border-radius: 50%;
    color: #fff;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 16px;
    flex-shrink: 0;
}

.avatar--assistant {
    background-color: #4385f1;
}

.avatar--user {
    background-color: #6b778a;
}

.message-main {
    width: calc(100% - 50px);
    max-width: 710px;
}

.bubble {
    border-radius: 14px;
    font-size: 18px;
    line-height: 1.7;
    padding: 14px 18px;
    border: 1px solid transparent;
    color: #2f3642;
}

.text {
    margin: 0;
    white-space: pre-wrap;
    word-break: break-word;
}

.bubble--assistant {
    background: #f2f1ed;
    border-color: #d8dce4;
}

.bubble--user {
    background: #d8dde8;
}

.time {
    margin: 7px 0 0;
    color: #9ea6b4;
    font-size: 13px;
}

.source-collapse {
    margin-top: 10px;
    font-size: 14px;
    color: #526173;
}

.source-summary {
    cursor: pointer;
    user-select: none;
    color: #4385f1;
    font-weight: 500;
}

.source-list {
    margin-top: 8px;
    padding: 10px 12px;
    border: 1px solid #d8dce4;
    border-radius: 8px;
    background: rgba(255, 255, 255, 0.45);
}

.source-item {
    padding: 8px 0;
    line-height: 1.6;
}

.source-item + .source-item {
    border-top: 1px solid #d8dce4;
}

.source-meta {
    display: flex;
    justify-content: space-between;
    gap: 12px;
}

.source-file {
    word-break: break-word;
}

.source-score {
    flex-shrink: 0;
    color: #7b8290;
}

.source-text {
    margin: 6px 0 0;
    color: #3f4856;
    white-space: pre-wrap;
    word-break: break-word;
}

.source-text--clamped {
    display: -webkit-box;
    -webkit-line-clamp: 3;
    -webkit-box-orient: vertical;
    overflow: hidden;
}

.source-toggle {
    margin-top: 4px;
    padding: 0;
    border: 0;
    background: transparent;
    color: #4385f1;
    cursor: pointer;
}

.interview-card {
    margin-top: 10px;
    border: 1px solid #cfd8e6;
    border-radius: 8px;
    background: #f7f9fc;
    color: #2f4660;
    padding: 8px 12px;
    cursor: pointer;
}
</style>

<!-- non-scoped: Markdown 渲染内容的全局美化样式 -->
<style>
.markdown-body {
    line-height: 1.7;
    word-break: break-word;
}

.markdown-body p {
    margin: 0 0 10px;
}

.markdown-body p:last-child {
    margin-bottom: 0;
}

.markdown-body strong {
    font-weight: 600;
}

.markdown-body em {
    font-style: italic;
}

.markdown-body a {
    color: #4385f1;
    text-decoration: none;
}

.markdown-body a:hover {
    text-decoration: underline;
}

.markdown-body ul,
.markdown-body ol {
    padding-left: 22px;
    margin: 6px 0;
}

.markdown-body li {
    margin-bottom: 4px;
}

.markdown-body blockquote {
    margin: 10px 0;
    padding: 8px 16px;
    border-left: 4px solid #4385f1;
    background: rgba(67, 133, 241, 0.06);
    border-radius: 0 6px 6px 0;
    color: #555;
}

.markdown-body blockquote p {
    margin: 0;
}

/* 行内代码 */
.markdown-body code {
    font-family: 'SF Mono', 'Fira Code', 'Consolas', monospace;
    font-size: 0.88em;
    padding: 2px 6px;
    background: rgba(0, 0, 0, 0.06);
    border-radius: 4px;
    color: #d63384;
}

/* 代码块 */
.markdown-body pre.code-block {
    position: relative;
    margin: 12px 0;
    padding: 16px 18px;
    background: #1e1e2e; /* 深色背景 */
    border-radius: 8px;
    overflow-x: auto;
    font-size: 14px;
    line-height: 1.5;
}

/* 代码块右上角语言标识 */
.markdown-body pre.code-block::before {
    content: attr(data-lang);
    position: absolute;
    top: 6px;
    right: 12px;
    font-size: 12px;
    color: rgba(255, 255, 255, 0.4);
    text-transform: uppercase;
    letter-spacing: 0.5px;
}

.markdown-body pre.code-block code {
    background: none;
    padding: 0;
    color: #cdd6f4; /* 适配深色背景的文本颜色 */
    font-size: inherit;
}

/* 表格 */
.markdown-body table {
    width: 100%;
    border-collapse: collapse;
    margin: 12px 0;
    overflow-x: auto; /* 支持横向滚动 */
    display: block;
}

.markdown-body table thead {
    background: #e8ecf4;
}

.markdown-body table th,
.markdown-body table td {
    padding: 8px 14px;
    border: 1px solid #d0d5dd;
    text-align: left;
    white-space: nowrap;
}

.markdown-body table tbody tr:nth-child(even) {
    background: #f6f8fc; /* 斑马纹 */
}

.markdown-body table tbody tr:hover {
    background: #e3edfa; /* 悬浮高亮 */
}

/* 标题 */
.markdown-body h1,
.markdown-body h2,
.markdown-body h3,
.markdown-body h4,
.markdown-body h5,
.markdown-body h6 {
    margin: 16px 0 8px;
    line-height: 1.4;
    font-weight: 600;
}

.markdown-body h1 {
    font-size: 1.5em;
}
.markdown-body h2 {
    font-size: 1.3em;
}
.markdown-body h3 {
    font-size: 1.15em;
}
.markdown-body h4 {
    font-size: 1.05em;
}

.markdown-body hr {
    border: none;
    border-top: 1px solid #d0d5dd;
    margin: 16px 0;
}

.markdown-body img {
    max-width: 100%;
    border-radius: 6px;
}

.markdown-body input[type='checkbox'] {
    margin-right: 6px;
}
</style>
