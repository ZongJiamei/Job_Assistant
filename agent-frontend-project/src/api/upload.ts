
import api, { type ApiResponse } from './http'

// 头像上传接口的响应结构
export interface UploadAvatarResponse {
  message: string
  avatar_url: string | null
}

/**
 * 上传用户头像
 * upload_purpose=1 表示头像用途，storage_scene=3 表示头像存储场景
 */
export async function uploadAvatar(file: File): Promise<UploadAvatarResponse> {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('upload_purpose', '1')
  formData.append('storage_scene', '3')

  const { data: { data } } = await api.post<ApiResponse<UploadAvatarResponse>>(
    '/upload/file',
    formData,
    {
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    }
  )
  return data
}

// 文档分类：简历 / 学习资料 / 通用文档
export type DocCategory = 'resume' | 'study_material' | 'general'

// 文档上传接口的响应结构
export interface UploadDocumentResponse {
  message: string
  resource_id: number // 资源 ID，后续业务操作需用到
  file_path: string
  file_hash: string
  resource_type: number
  storage_scene: number
  upload_purpose: number
  doc_category: string | null
  expire_time: string | null
  is_deduplicated: boolean // 是否命中去重（命中则未重复存储）
  avatar_url: string | null
}

/**
 * 上传业务文档（PDF / Word / TXT 等）
 * upload_purpose=0 表示文档用途，storage_scene=0 表示文档存储场景
 */
export async function uploadDocument(
  file: File,
  docCategory: DocCategory
): Promise<UploadDocumentResponse> {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('upload_purpose', '0')
  formData.append('storage_scene', '0')
  formData.append('doc_category', docCategory)

  const { data: { data } } = await api.post<ApiResponse<UploadDocumentResponse>>(
    '/upload/file',
    formData,
    {
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    }
  )
  return data
}
