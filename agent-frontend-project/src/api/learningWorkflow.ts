import api, { type ApiResponse } from './http'

export type LearningAnswerItem = {
  question_id: string
  value: unknown
}

export type LearningWorkflowSubmitResponse = {
  run_id: string
  status: string
  score: number
  evaluation: Record<string, unknown>
  weaknesses: string[]
  review: string
}

export async function submitLearningWorkflowAnswers(runId: string, answers: LearningAnswerItem[]) {
  const { data: { data } } = await api.post<ApiResponse<LearningWorkflowSubmitResponse>>(
    `/learning-workflows/${runId}/submit`,
    { answers }
  )
  return data
}
