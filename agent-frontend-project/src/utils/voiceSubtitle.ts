import type { VoiceInterviewQaItem } from '@/types/chat'

export type RawSubtitleItem = {
    id?: string
    userId?: string
    user_id?: string
    uid?: string
    text?: string
    content?: string
    sentence?: string
    roundId?: number | string
    sequence?: number | string
    startTime?: number
    start_time?: number
}

export type SubtitleRole = 'user' | 'ai'

export type SubtitleMessage = {
    id: string
    role: SubtitleRole
    userId: string
    text: string
    updatedAt: number
}

export type SubtitleIdentity = {
    userId: string
    botId: string
}

export type NormalizedSubtitle = {
    id: string
    role: SubtitleRole
    userId: string
    text: string
}

const SUBV_MAGIC = 0x73756276

// 将 RTC 回调中可能出现的 ArrayBuffer / TypedArray 统一转成 ArrayBuffer，便于后续按字节解析。
const toArrayBuffer = (message: unknown): ArrayBuffer | null => {
    if (message instanceof ArrayBuffer) return message
    if (!ArrayBuffer.isView(message)) return null

    const bytes = new Uint8Array(message.buffer, message.byteOffset, message.byteLength)
    const copied = new Uint8Array(bytes.byteLength)
    copied.set(bytes)
    return copied.buffer
}

// 解析 RTC 字幕消息。
// 火山 RTC 字幕通常采用 subv 二进制协议：4 字节 magic + 4 字节 JSON 长度 + JSON 内容。
// 这里同时兼容 SDK 回调外层包了一层对象、或调试环境直接传入 JSON 字符串的情况。
export const parseSubv = (message: unknown): { data: RawSubtitleItem[] } | null => {
    try {
        if (message && typeof message === 'object' && !ArrayBuffer.isView(message)) {
            const data =
                (message as { data?: unknown; message?: unknown; binary?: unknown }).data ||
                (message as { data?: unknown; message?: unknown; binary?: unknown }).message ||
                (message as { data?: unknown; message?: unknown; binary?: unknown }).binary
            if (data) return parseSubv(data)
        }

        if (typeof message === 'string') {
            const parsed = JSON.parse(message) as { data?: RawSubtitleItem[] }
            return Array.isArray(parsed.data) ? { data: parsed.data } : null
        }

        const buffer = toArrayBuffer(message)
        if (!buffer || buffer.byteLength < 8) return null

        const dataView = new DataView(buffer)
        if (dataView.getUint32(0) !== SUBV_MAGIC) return null

        const length = dataView.getUint32(4)
        if (buffer.byteLength - 8 !== length) return null

        const text = new TextDecoder('utf-8').decode(new Uint8Array(buffer, 8, length))
        const parsed = JSON.parse(text) as { data?: RawSubtitleItem[] }
        return Array.isArray(parsed.data) ? { data: parsed.data } : null
    } catch {
        return null
    }
}

// 将不同字段名的原始字幕统一成页面可消费的结构，并过滤非当前用户/AI 的消息。
export const normalizeSubtitle = (
    item: RawSubtitleItem,
    identity: SubtitleIdentity,
    fallbackIndex: number,
): NormalizedSubtitle | null => {
    const userId = item.userId || item.user_id || item.uid || ''
    const text = item.text || item.content || item.sentence || ''
    if (!userId || !text) return null

    const role = userId === identity.userId ? 'user' : userId === identity.botId ? 'ai' : null
    if (!role) return null

    return {
        id: item.id || `${role}_${item.roundId ?? item.sequence ?? fallbackIndex}`,
        role,
        userId,
        text,
    }
}

// AI 字幕可能是增量下发的：例如先来“你好”，再来“你好，请介绍项目”。
// 合并时尽量保留更完整的文本，避免页面重复显示同一段内容。
export const mergeAiText = (current: string, incoming: string) => {
    if (!current) return incoming
    if (!incoming) return current
    if (incoming.startsWith(current) || (incoming.length > current.length && incoming.includes(current))) {
        return incoming
    }
    if (current.includes(incoming) || current.endsWith(incoming)) return current
    return current + incoming
}

// 按字幕 id 更新已有消息；新一轮字幕则追加到列表末尾。
// 用户字幕直接覆盖为最新文本，AI 字幕用 mergeAiText 合并增量内容。
export const upsertSubtitleMessage = (
    messages: SubtitleMessage[],
    subtitle: NormalizedSubtitle,
): SubtitleMessage[] => {
    const now = Date.now()
    const index = messages.findIndex((item) => item.id === subtitle.id)
    if (index < 0) {
        return [...messages, { ...subtitle, updatedAt: now }]
    }

    return messages.map((item) =>
        item.id === subtitle.id
            ? {
                  ...item,
                  text: subtitle.role === 'ai' ? mergeAiText(item.text, subtitle.text) : subtitle.text,
                  updatedAt: now,
              }
            : item,
    )
}

// 将页面消息列表整理成后端 Interview.qa_object 需要的一问一答结构。
// 规则：AI 消息作为 question，紧随其后的用户消息合并为 answer。
export const buildQaObject = (messages: SubtitleMessage[]): VoiceInterviewQaItem[] => {
    const next: VoiceInterviewQaItem[] = []
    messages.forEach((item) => {
        const text = item.text.trim()
        if (!text) return
        if (item.role === 'ai') {
            next.push({ question: text, answer: '' })
            return
        }
        const current = next[next.length - 1]
        if (current) {
            current.answer = current.answer ? `${current.answer}\n${text}` : text
        } else {
            next.push({ question: '', answer: text })
        }
    })
    return next.filter((item) => item.question || item.answer)
}
