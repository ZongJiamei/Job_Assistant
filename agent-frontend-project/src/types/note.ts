export type Note = {
  id: number
  title: string
  content: string
  note_type?: string | null
  tags?: string[]
  metadata?: Record<string, unknown>
  source_run_id?: string | null
  created_at?: number
  updated_at?: number
}

export type NoteListResponse = {
  page: number
  page_size: number
  total: number
  has_more: boolean
  notes: Note[]
}

export type NoteDetailResponse = {
  note: Note
}

export type NoteCreateRequest = {
  title: string
  content: string
  note_type?: string | null
  tags?: string[]
  metadata?: Record<string, unknown>
  source_run_id?: string | null
}

export type NoteCreateResponse = {
  note: Note
}

export type NoteUpdateRequest = Partial<{
  title: string | null
  content: string | null
  note_type: string | null
  tags: string[] | null
  metadata: Record<string, unknown> | null
}>

export type NoteUpdateResponse = {
  note: Note
}

export type NoteListParams = {
  page: number
  page_size: number
  note_type?: string | null
  keyword?: string | null
}
