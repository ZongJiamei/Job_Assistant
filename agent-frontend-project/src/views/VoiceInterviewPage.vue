<script setup lang="ts">
import VERTC, { MediaType } from '@volcengine/rtc'
import { ElMessage } from 'element-plus'
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { finishVoiceInterview } from '@/api/chat'
import type { VoiceInterviewConfig } from '@/types/chat'
import {
    buildQaObject,
    normalizeSubtitle,
    parseSubv,
    upsertSubtitleMessage,
    type RawSubtitleItem,
    type SubtitleMessage,
} from '@/utils/voiceSubtitle'

type ConnectionState = 'idle' | 'connecting' | 'connected' | 'error'

type VertcEngine = {
    on: (eventName: string, handler: (...args: unknown[]) => void) => void
    subscribeStream: (userId: string, mediaType: unknown) => Promise<void>
    joinRoom: (
        token: string,
        roomId: string,
        userInfo: { userId: string },
        options: { isAutoSubscribeAudio: boolean; isAutoSubscribeVideo: boolean },
    ) => Promise<void>
    startAudioCapture: () => Promise<void>
    publishStream: (mediaType: unknown) => Promise<void>
    unpublishStream?: (mediaType: unknown) => Promise<void>
    stopAudioCapture?: () => Promise<void>
    leaveRoom?: () => Promise<void>
}

type VertcSdk = {
    createEngine: (appId: string) => VertcEngine
    destroyEngine: (engine: VertcEngine) => void
    events: {
        onUserPublishStream: string
        onRoomBinaryMessageReceived: string
    }
}

const rtc = VERTC as unknown as VertcSdk

const route = useRoute()
const router = useRouter()

// 语音面试页只依赖确认接口返回的 interview_id 与 voice 入房参数。
const interviewId = ref(Number(route.query.interview_id || 0))
const voice = ref<VoiceInterviewConfig | null>(null)
const engine = ref<VertcEngine | null>(null)
const running = ref(false)
const connecting = ref(false)
const finishing = ref(false)
const state = ref<ConnectionState>('idle')
const logs = ref<SubtitleMessage[]>([])
const subBox = ref<HTMLElement | null>(null)
const startedAt = ref(0)

const stateTextMap: Record<ConnectionState, string> = {
    idle: '未连接',
    connecting: '连接中',
    connected: '已连接，可以说话',
    error: '连接错误',
}

const stateText = computed(() => stateTextMap[state.value])

// RTC SDK 通过 npm 包导入，避免依赖 index.html 中额外挂载 window.VERTC。

// 从 router.push 的 history state 中取 voice，防止 rtc_token 出现在地址栏。
const readRouteState = () => {
    const currentState = history.state as { voice?: VoiceInterviewConfig }
    if (currentState.voice) {
        voice.value = currentState.voice
    }
}

// 同一条字幕可能被 RTC 多次更新，用 id 做 upsert，避免页面重复气泡。
const upsertSubtitle = (item: RawSubtitleItem) => {
    if (!voice.value) return
    const subtitle = normalizeSubtitle(
        item,
        { userId: voice.value.user_id, botId: voice.value.bot_id },
        logs.value.length,
    )
    if (!subtitle) {
        console.warn('[RTC subtitle] ignored item:', {
            item,
            expectedUserId: voice.value.user_id,
            expectedBotId: voice.value.bot_id,
        })
        return
    }
    logs.value = upsertSubtitleMessage(logs.value, subtitle)
    nextTick(() => {
        if (subBox.value) subBox.value.scrollTop = subBox.value.scrollHeight
    })
}

// 自动入房、订阅远端 AI 音频、开启麦克风采集并发布本地音频。
const startRtc = async () => {
    if (!voice.value || running.value || connecting.value) return

    connecting.value = true
    state.value = 'connecting'
    startedAt.value = Date.now()
    try {
        const rtcEngine = rtc.createEngine(voice.value.app_id)
        engine.value = rtcEngine

        // AI Bot 发布音频后立即订阅，保证能听到欢迎语和追问。
        rtcEngine.on(rtc.events.onUserPublishStream, async (event) => {
            const userId = (event as { userId?: string }).userId
            if (userId) {
                await rtcEngine.subscribeStream(userId, MediaType.AUDIO)
            }
        })

        // 字幕通过房间二进制消息下发，解析成功后进入左右气泡展示。
        rtcEngine.on(rtc.events.onRoomBinaryMessageReceived, (...args) => {
            const event = args[0] as
                | { message?: unknown; data?: unknown; binary?: unknown }
                | undefined
            const msg = args[1] || event?.message || event?.data || event?.binary || args[0]
            const obj = parseSubv(msg)
            if (!obj || !Array.isArray(obj.data)) {
                console.warn('[RTC subtitle] parse failed:', {
                    payloadType: Object.prototype.toString.call(msg),
                    byteLength: msg instanceof ArrayBuffer ? msg.byteLength : undefined,
                })
                return
            }
            console.log('[RTC subtitle] received:', obj.data.length)
            obj.data.forEach(upsertSubtitle)
        })

        await rtcEngine.joinRoom(
            voice.value.rtc_token,
            voice.value.room_id,
            { userId: voice.value.user_id },
            { isAutoSubscribeAudio: true, isAutoSubscribeVideo: false },
        )
        await rtcEngine.startAudioCapture()
        await rtcEngine.publishStream(MediaType.AUDIO)

        running.value = true
        state.value = 'connected'
    } catch (error) {
        state.value = 'error'
        ElMessage.error(error instanceof Error ? error.message : '语音面试连接失败')
        await cleanupRtc()
    } finally {
        connecting.value = false
    }
}

// 页面离开或挂断后释放 RTC 资源，避免麦克风继续占用。
const cleanupRtc = async () => {
    const rtcEngine = engine.value
    if (!rtcEngine) {
        running.value = false
        return
    }
    try {
        await rtcEngine.unpublishStream?.(MediaType.AUDIO)
        await rtcEngine.stopAudioCapture?.()
        await rtcEngine.leaveRoom?.()
        rtc.destroyEngine(rtcEngine)
    } finally {
        engine.value = null
        running.value = false
        connecting.value = false
        if (state.value !== 'error') {
            state.value = 'idle'
        }
    }
}

// 挂断时一次性把本地维护的问答和持续时长提交给后端落库。
const finishInterview = async () => {
    if (!interviewId.value || finishing.value) return
    finishing.value = true
    try {
        await finishVoiceInterview(interviewId.value, {
            qa_object: buildQaObject(logs.value),
            interview_duration: startedAt.value
                ? Math.floor((Date.now() - startedAt.value) / 1000)
                : 0,
        })
        await cleanupRtc()
        ElMessage.success('语音面试已结束')
        await router.replace('/interview-room')
    } finally {
        finishing.value = false
    }
}

onMounted(async () => {
    readRouteState()
    console.log('[RTC voice] init params:', {
        interviewId: interviewId.value,
        appId: voice.value?.app_id,
        roomId: voice.value?.room_id,
        userId: voice.value?.user_id,
        botId: voice.value?.bot_id,
    })
    if (!interviewId.value || !voice.value) {
        state.value = 'error'
        ElMessage.error('缺少语音面试参数')
        return
    }
    await startRtc()
})

onBeforeUnmount(() => {
    cleanupRtc()
})
</script>

<template>
    <div class="voice-interview">
        <header class="voice-interview__header">
            <div>
                <p class="voice-interview__eyebrow">语音面试</p>
                <h1>AI 实时语音面试</h1>
            </div>
            <el-tag
                :type="state === 'connected' ? 'success' : state === 'error' ? 'danger' : 'info'">
                {{ stateText }}
            </el-tag>
        </header>

        <main ref="subBox" class="voice-interview__messages">
            <div v-if="!logs.length" class="voice-interview__empty">等待字幕消息...</div>
            <div
                v-for="item in logs"
                :key="item.id"
                class="subtitle-row"
                :class="{ 'subtitle-row--user': item.role === 'user' }">
                <div class="subtitle-bubble">
                    <span>{{ item.role === 'user' ? '我' : 'AI' }}</span>
                    <p>{{ item.text }}</p>
                </div>
            </div>
        </main>

        <footer class="voice-interview__footer">
            <div class="voice-interview__actions">
                <el-button type="danger" :loading="finishing" @click="finishInterview"
                    >挂断</el-button
                >
            </div>
            <div v-if="voice" class="voice-interview__meta">
                <span>房间：{{ voice.room_id }}</span>
                <span>用户：{{ voice.user_id }}</span>
                <span>AI Bot：{{ voice.bot_id }}</span>
            </div>
        </footer>
    </div>
</template>

<style scoped lang="scss">
.voice-interview {
    min-height: 100vh;
    display: flex;
    flex-direction: column;
    background: #f4f7fb;
}

.voice-interview__header {
    height: 88px;
    padding: 0 32px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    border-bottom: 1px solid #e3e8f2;
    background: #fff;

    h1 {
        margin: 4px 0 0;
        font-size: 24px;
        color: #1f2d3d;
    }
}

.voice-interview__eyebrow {
    margin: 0;
    color: #6b778c;
    font-size: 13px;
}

.voice-interview__messages {
    flex: 1;
    min-height: 0;
    padding: 28px 32px;
    overflow: auto;
    display: flex;
    flex-direction: column;
    gap: 14px;
}

.voice-interview__empty {
    margin: auto;
    color: #8a95a8;
}

.subtitle-row {
    display: flex;
    justify-content: flex-start;
}

.subtitle-row--user {
    justify-content: flex-end;

    .subtitle-bubble {
        background: #337ecc;
        color: #fff;

        span {
            color: rgba(255, 255, 255, 0.78);
        }
    }
}

.subtitle-bubble {
    max-width: 64%;
    padding: 12px 14px;
    border-radius: 12px;
    background: #fff;
    box-shadow: 0 6px 18px rgba(31, 45, 61, 0.08);
    color: #263445;

    span {
        display: block;
        margin-bottom: 6px;
        font-size: 12px;
        color: #7a869a;
    }

    p {
        margin: 0;
        line-height: 1.7;
        white-space: pre-wrap;
    }
}

.voice-interview__footer {
    padding: 18px 32px 22px;
    border-top: 1px solid #e3e8f2;
    background: #fff;
}

.voice-interview__actions {
    display: flex;
    justify-content: center;
}

.voice-interview__meta {
    margin-top: 14px;
    display: flex;
    justify-content: center;
    gap: 24px;
    color: #6b778c;
    font-size: 13px;
}
</style>
