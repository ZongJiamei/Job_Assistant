export type SegmentType = 'file' | 'image' | 'audio'

export type MessageSegment = {
  type: SegmentType
  name?: string
  url?: string
  resource_id?: number
}

export type KnowledgeSource = {
  file_name: string
  score: number
  chunk_index?: number
  resource_id?: number
  text?: string
  text_preview?: string
}

export type AgentOption = {
  label: string
  value: string
}

export type ChatSendPayload = {
  text: string
  agentName?: string
}

export type LearningQuizOption = {
  value: string
  label: string
}

export type LearningQuizQuestion = {
  id: string
  type: 'radio' | 'checkbox' | 'textarea'
  stem: string
  options: LearningQuizOption[]
  required?: boolean
  points?: number
}

export type LearningQuiz = {
  title?: string
  description?: string
  question_count?: number
  questions: LearningQuizQuestion[]
}

export type LearningQuizPayload = {
  type?: string
  version?: number
  run_id?: string
  status?: string
  quiz?: LearningQuiz
}

export type InterviewBackground = {
  target_job: string
  target_level: string
  years_experience: string
  target_skills: string
  project_experience: string
  weak_topics: string
  opening_question: string
}

export type InterviewPendingConfirmationData = {
  confirmation_required: boolean
  background: InterviewBackground
}

export type ConfirmInterviewPayload = {
  run_id: string
  session_id: number
  background: InterviewBackground
}

export type ConfirmInterviewResponse = {
  interview_id: number
  session_id: number
  opening_question: string
  voice: VoiceInterviewConfig
}

export type VoiceInterviewConfig = {
  app_id: string
  room_id: string
  user_id: string
  bot_id: string
  rtc_token: string
}

export type VoiceInterviewQaItem = {
  question: string
  answer: string
}

export type FinishVoiceInterviewPayload = {
  qa_object: VoiceInterviewQaItem[]
  interview_duration: number
}

export type SessionItem = {
  id: number
  session_model: number
  title: string
  created_at: number
}

export type SessionListResponse = {
  page: number
  page_size: number
  total: number
  has_more: boolean
  sessions: SessionItem[]
}

export type SessionRecord = {
  id: number
  request_id: string
  status: number
  interview_id?: number
  request_text: string
  response_text: string
  request_segments: MessageSegment[]
  response_segments: MessageSegment[]
  response_payload?: Record<string, unknown> | null
  sources?: KnowledgeSource[]
  created_at: number
}

export type SessionMessagesResponse = {
  session_id: number
  page: number
  page_size: number
  has_more: boolean
  messages: SessionRecord[]
}

export type InterviewQaItem = {
  question: string
  answer: string
}

export type InterviewDetail = {
  id: number
  session_id: number
  message_id: number
  qa_object: InterviewQaItem[]
  interview_duration: number
  status: number
  created_at: number
  updated_at: number
}

export type UiMessage = {
  id: string
  role: 'assistant' | 'user'
  text: string
  createdAt: number
  segments: MessageSegment[]
  requestId?: string
  responsePayload?: Record<string, unknown> | null
  sources?: KnowledgeSource[]
  status?: number
  interviewId?: number
}

export const isKnowledgeCard = (payload?: Record<string, unknown> | null) =>
  payload?.type === 'knowledge_card'
