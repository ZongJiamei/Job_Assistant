import { ref } from 'vue'
import { ElLoading } from 'element-plus'
import { streamChat } from '@/api/streamChat'
import type { AgentTaskResult } from '@/api/streamChat'
import type { ChatSendPayload, KnowledgeSource, MessageSegment, UiMessage } from '@/types/chat'
import { isKnowledgeCard } from '@/types/chat'

// 用于写入流式消息内容的接口
type PendingWriter = {
  appendDelta: (delta: string) => void
  finish: (fullText: string, sources?: KnowledgeSource[] | null) => void
  applyAssistant?: (patch: Partial<UiMessage>) => void
}

// useSessionStreamSender 选项参数类型
type UseSessionStreamSenderOptions = {
  sessionModel: 0 | 1 | 2 // 会话模型类型
  getActiveSessionId: () => number | null // 获取当前会话ID
  createPending: (text: string, sessionId: number) => PendingWriter // 生成待发送消息的写入器
  onTaskResult?: (
    result: AgentTaskResult,
    context: { sessionId: number; pending: PendingWriter }
  ) => Promise<boolean | void> | boolean | void // 可选，处理工作流 JSON 结果
  syncAfterDone?: (sessionId: number) => Promise<void> // 可选，消息发送完触发同步
  onError?: (message: string) => void // 可选，错误时回调
}

const normalizePayload = (payload: string | ChatSendPayload): ChatSendPayload => {
  if (typeof payload === 'string') {
    return { text: payload }
  }
  return payload
}

const getAgentLoadingText = (agentName?: string) => {
  // if (agentName === 'quiz_generate_workflow') return '正在生成学习测评题目，请稍候...'
  // if (agentName === 'interview_host') return '正在生成面试内容，请稍候...'
  // if (agentName === 'difficulty_learner') return '正在生成知识卡和播客音频，大约需要 1～3 分钟...'
  // return agentName ? '智能体功能正在运行，请稍候...' : ''
  return agentName ? '正在生成，请稍候...' : ''
}

const knowledgeCardPatch = (data: Record<string, unknown>): Partial<UiMessage> | null => {
  if (!isKnowledgeCard(data)) return null
  const title = typeof data.title === 'string' && data.title.trim() ? data.title : '知识卡'
  const segments: MessageSegment[] = []
  if (typeof data.image_url === 'string' && data.image_url) {
    segments.push({
      type: 'image',
      name: title,
      url: data.image_url,
      resource_id: typeof data.resource_id === 'number' ? data.resource_id : undefined,
    })
  }
  if (typeof data.audio_url === 'string' && data.audio_url) {
    segments.push({
      type: 'audio',
      name: '知识卡播客',
      url: data.audio_url,
      resource_id: typeof data.audio_resource_id === 'number' ? data.audio_resource_id : undefined,
    })
  }
  return {
    text: title,
    segments,
    responsePayload: { type: 'knowledge_card', title },
  }
}

// 用于发送聊天流式消息的逻辑复用 Hook
export function useSessionStreamSender(options: UseSessionStreamSenderOptions) {
  // 标记当前是否处于发送中
  const sending = ref(false)
  // 记录当前会话的流请求代号，自增用于中止控制
  const streamEpoch = ref(0)

  // 停止当前激活的流（通过自增 epoch，让未来的流回调失效）
  const stopActiveStream = () => {
    streamEpoch.value += 1
    sending.value = false
  }

  // 发送流式请求
  const send = async (payload: string | ChatSendPayload) => {
    const { text, agentName } = normalizePayload(payload)
    const sessionId = options.getActiveSessionId()
    // 未选中会话或已有请求在发送中，直接返回
    if (!sessionId || sending.value) {
      return
    }

    // 标记当前请求的 epoch，确保流回调只响应最新的请求
    const requestEpoch = streamEpoch.value + 1
    streamEpoch.value = requestEpoch
    sending.value = true

    // 创建“占位消息”写入控制器
    const pending = options.createPending(text, sessionId)
    const loadingText = getAgentLoadingText(agentName)
    const loading = loadingText
      ? ElLoading.service({
          lock: true,
          text: loadingText,
          background: 'rgba(255, 255, 255, 0.6)',
        })
      : undefined

    try {
      const result = await streamChat({
        sessionId,
        sessionModel: options.sessionModel,
        requestText: text,
        agentName,
        onEvent: (event) => {
          // 非本轮请求或会话已变化时跳过，防止旧流回调串写
          if (requestEpoch !== streamEpoch.value || options.getActiveSessionId() !== sessionId) {
            return
          }
          if (event.type === 'delta') {
            pending.appendDelta(event.text || '')
          }
          if (event.type === 'done') {
            pending.finish(event.response_text || '', event.sources)
          }
          if (event.type === 'error') {
            options.onError?.(event.message || '流式请求失败')
          }
        }
      })
      if (result && requestEpoch === streamEpoch.value && options.getActiveSessionId() === sessionId) {
        const cardPatch = knowledgeCardPatch(result.data || {})
        if (cardPatch) {
          pending.applyAssistant?.(cardPatch)
        }
        const handled = await options.onTaskResult?.(result, { sessionId, pending })
        if (handled) {
          return
        }
        await options.syncAfterDone?.(sessionId)
      }
    } catch (error) {
      const err = error as Error
      // 只处理本轮请求的错误
      if (requestEpoch === streamEpoch.value) {
        options.onError?.(err.message || '流式请求失败')
      }
    } finally {
      // 不是当前流，直接返回避免重入
      if (requestEpoch !== streamEpoch.value) {
        loading?.close()
        return
      }
      loading?.close()
      sending.value = false
    }
  }

  // 导出 sending 标记、停止流和发送主逻辑
  return {
    sending,
    stopActiveStream,
    send
  }
}
