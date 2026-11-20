import api, { type ApiResponse } from './http'
import type {
  NoteCreateRequest,
  NoteCreateResponse,
  NoteDetailResponse,
  NoteListParams,
  NoteListResponse,
  NoteUpdateRequest,
  NoteUpdateResponse
} from '@/types/note'

// 分页获取当前用户的笔记标题列表。
export async function listNotes(params: NoteListParams) {
  const { data: { data } } = await api.get<ApiResponse<NoteListResponse>>('/notes', { params })
  return data
}

// 获取当前用户单篇笔记详情；后端 data 外还有 note 包裹层。
export async function getNote(noteId: number) {
  const { data: { data } } = await api.get<ApiResponse<NoteDetailResponse>>(`/notes/${noteId}`)
  return data.note
}

// 创建当前用户笔记；后端返回 data.note。
export async function createNote(payload: NoteCreateRequest) {
  const { data: { data } } = await api.post<ApiResponse<NoteCreateResponse>>('/notes', payload)
  return data.note
}

// 更新当前用户笔记，只修改请求中传入的字段。
export async function updateNote(noteId: number, payload: NoteUpdateRequest) {
  const { data: { data } } = await api.put<ApiResponse<NoteUpdateResponse>>(`/notes/${noteId}`, payload)
  return data.note
}

// 删除当前用户笔记。
export async function deleteNote(noteId: number) {
  const { data: { data } } = await api.delete<ApiResponse<unknown>>(`/notes/${noteId}`)
  return data
}
