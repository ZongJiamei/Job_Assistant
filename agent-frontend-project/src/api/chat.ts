import api, { type ApiResponse } from './http'
import type {
  ConfirmInterviewPayload,
  ConfirmInterviewResponse,
  FinishVoiceInterviewPayload,
  InterviewDetail,
  SessionListResponse,
  SessionMessagesResponse,
} from '@/types/chat'

// 会话列表：按会话模式（学习/面试/笔记）分页查询。
export async function getSessions(params: { page: number; page_size: number; session_model: 0 | 1 | 2 }) {
  const { data: { data } } = await api.get<ApiResponse<SessionListResponse>>('/sessions', { params })
  return data
}

// 创建会话主题。
export async function createSession(payload: { title: string; session_model: number }) {
  const { data: { data } } = await api.post<ApiResponse<{ message: string; session: SessionListResponse['sessions'][number] }>>(
    '/sessions',
    payload
  )
  return data
}

// 编辑会话标题；后端会校验 session_model 与会话归属。
export async function updateSessionTitle(
  sessionId: number,
  payload: { title: string },
  sessionModel: 0 | 1 | 2
) {
  const { data: { data } } = await api.put<ApiResponse<{ message: string; session: SessionListResponse['sessions'][number] }>>(
    `/sessions/${sessionId}`,
    payload,
    { params: { session_model: sessionModel } }
  )
  return data
}

// 删除会话，并联动删除该会话的聊天消息/面试记录/资源。
export async function deleteSession(sessionId: number, sessionModel: 0 | 1 | 2) {
  const { data: { data } } = await api.delete<ApiResponse<{
    message: string
    session_id: number
    deleted_messages: number
    deleted_interviews: number
    deleted_resources: number
  }>>(`/sessions/${sessionId}`, { params: { session_model: sessionModel } })
  return data
}

// 按会话分页拉取聊天记录（正文 + 附件段）。
export async function getSessionMessages(
  sessionId: number,
  params: { page: number; page_size: number; session_model: 0 | 1 | 2 }
) {
  const { data: { data } } = await api.get<ApiResponse<SessionMessagesResponse>>(`/sessions/${sessionId}/messages`, { params })
  return data
}

// 面试详情：用于 status=1 的“面试卡片”点击后弹窗展示。
export async function getInterviewDetail(interviewId: number) {
  const { data: { data } } = await api.get<ApiResponse<InterviewDetail>>(`/interviews/${interviewId}`)
  return data
}

// 确认面试背景并创建正式面试记录。
export async function confirmInterview(payload: ConfirmInterviewPayload) {
  const { data: { data } } = await api.post<ApiResponse<ConfirmInterviewResponse>>('/interviews/confirm', payload)
  return data
}

// 结束语音面试：提交字幕整理后的问答与面试时长。
export async function finishVoiceInterview(interviewId: number, payload: FinishVoiceInterviewPayload) {
  const { data: { data } } = await api.post<ApiResponse<{ message: string }>>(
    `/interviews/${interviewId}/voice/finish`,
    payload
  )
  return data
}
