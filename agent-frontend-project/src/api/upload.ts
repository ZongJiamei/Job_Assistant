import api from './http'

/**
 * 上传用户头像
 * @param file 头像文件对象
 */
export async function uploadAvatar(file: File) {
  const formData = new FormData()
  formData.append('file', file)
  // 头像应永久保存；默认的 storage_scene=0 是 30 天过期，会被清理任务删掉。
  formData.append('storage_scene', '3')
  // 1 = 用户头像，后端才会把路径写入 users.avatar。
  formData.append('upload_purpose', '1')

  // 注意：此接口需要认证，api 实例会自动附加 Token。
  // 后端 UploadResponse 的字段名是 file_path，不是 avatar_url。
  const { data } = await api.post<{ message: string; file_path: string }>(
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
