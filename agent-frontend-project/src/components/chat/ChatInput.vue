<script setup lang="ts">
import { Paperclip, Promotion, UploadFilled } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import type { UploadFile, UploadInstance, UploadRawFile } from 'element-plus'
import { computed, onMounted, ref, watch } from 'vue'
import { uploadDocument, type DocCategory } from '@/api/upload'
import type { AgentOption, ChatSendPayload } from '@/types/chat'

const props = defineProps<{
    disabled?: boolean
    agentOptions?: AgentOption[]
    agentStorageKey?: string
}>()

// send：发送文本消息
const emit = defineEmits<{
    send: [payload: ChatSendPayload]
}>()

const text = ref('')
const selectedAgentName = ref<string | undefined>()
const storageKey = computed(() => props.agentStorageKey || 'chat:selected-agent')
// 只有输入非空且未被禁用时才允许发送
const canSend = computed(() => text.value.trim().length > 0 && !props.disabled)

const isValidAgentName = (agentName?: string | null) =>
    !!agentName && !!props.agentOptions?.some((option) => option.value === agentName)

onMounted(() => {
    const cachedAgentName = window.sessionStorage.getItem(storageKey.value)
    if (isValidAgentName(cachedAgentName)) {
        selectedAgentName.value = cachedAgentName ?? undefined
    }
})

watch(
    () => props.agentOptions,
    () => {
        if (!isValidAgentName(selectedAgentName.value)) {
            selectedAgentName.value = undefined
            window.sessionStorage.removeItem(storageKey.value)
        }
    },
)

const toggleAgent = (agentName: string) => {
    selectedAgentName.value = selectedAgentName.value === agentName ? undefined : agentName
    if (selectedAgentName.value) {
        window.sessionStorage.setItem(storageKey.value, selectedAgentName.value)
        return
    }
    window.sessionStorage.removeItem(storageKey.value)
}

const onSend = () => {
    if (!canSend.value) {
        return
    }
    emit('send', {
        text: text.value.trim(),
        agentName: selectedAgentName.value,
    })
    text.value = ''
}

// Enter 发送，Shift+Enter 换行
const onKeydown = (event: KeyboardEvent) => {
    if (event.key === 'Enter' && !event.shiftKey) {
        event.preventDefault()
        onSend()
    }
}

// 允许上传的文件扩展名与 accept 属性字符串
const ACCEPT_EXT = ['.pdf', '.docx', '.txt']
const ACCEPT_ATTR = ACCEPT_EXT.join(',')

// 文档分类下拉选项
const docCategoryOptions: { label: string; value: DocCategory }[] = [
    { label: '简历', value: 'resume' },
    { label: '学习资料', value: 'study_material' },
    { label: '通用文档', value: 'general' },
]

// 上传弹窗状态
const dialogVisible = ref(false)
const uploadRef = ref<UploadInstance>()
const fileList = ref<UploadFile[]>([])
const selectedCategory = ref<DocCategory | ''>('')
const submitting = ref(false)

// 根据文件名后缀校验是否为允许的文件类型
const isExtAllowed = (fileName: string) => {
    const lower = fileName.toLowerCase()
    return ACCEPT_EXT.some((ext) => lower.endsWith(ext))
}

// 点击附件按钮：重置弹窗状态并打开
const onAttachClick = () => {
    fileList.value = []
    selectedCategory.value = ''
    dialogVisible.value = true
}

// 上传前校验：不允许的扩展名直接拦截
const onBeforeUpload = (rawFile: UploadRawFile) => {
    if (!isExtAllowed(rawFile.name)) {
        ElMessage.warning('仅支持 PDF / Word / TXT 文件')
        return false
    }
    return true
}

// 超出数量限制时的提示
const onExceed = () => {
    ElMessage.warning('一次仅支持上传一个文件')
}

// 只保留最后一个选择的文件，避免多文件累积
const onFileChange = (_file: UploadFile, files: UploadFile[]) => {
    fileList.value = files.slice(-1)
}

// 弹窗关闭时重置选择状态（提交中不允许重置）
const onDialogClose = () => {
    if (submitting.value) {
        return
    }
    uploadRef.value?.clearFiles()
    fileList.value = []
    selectedCategory.value = ''
}

// 提交按钮可用条件：已选文件 + 已选分类 + 未在提交中
const canSubmit = computed(
    () => fileList.value.length > 0 && !!selectedCategory.value && !submitting.value,
)

// 提交上传：调用 uploadDocument 接口，成功后 emit 通知父组件
const onSubmit = async () => {
    if (!canSubmit.value) {
        return
    }
    const rawFile = fileList.value[0]?.raw
    if (!rawFile) {
        ElMessage.error('文件读取失败，请重新选择')
        return
    }
    if (!isExtAllowed(rawFile.name)) {
        ElMessage.warning('仅支持 PDF / Word / TXT 文件')
        return
    }
    submitting.value = true
    try {
        const res = await uploadDocument(rawFile, selectedCategory.value as DocCategory)
        ElMessage.success(res.is_deduplicated ? '文件已存在，已复用' : '文件上传成功')
        dialogVisible.value = false
        uploadRef.value?.clearFiles()
        fileList.value = []
        selectedCategory.value = ''
    } catch (err) {
        const message = err instanceof Error ? err.message : '上传失败，请稍后重试'
        ElMessage.error(message)
    } finally {
        submitting.value = false
    }
}
</script>

<template>
    <section class="chat-input">
        <el-input
            v-model="text"
            class="chat-input__field"
            type="textarea"
            resize="none"
            :rows="3"
            :disabled="disabled"
            placeholder="输入你的回答..."
            @keydown="onKeydown" />
        <div class="chat-input__actions">
            <el-button class="icon-btn" :disabled="disabled" @click="onAttachClick">
                <el-icon><Paperclip /></el-icon>
            </el-button>
            <div v-if="agentOptions?.length" class="agent-options">
                <button
                    v-for="option in agentOptions"
                    :key="option.value"
                    type="button"
                    class="agent-option"
                    :class="{ 'agent-option--active': selectedAgentName === option.value }"
                    :disabled="disabled"
                    @click="toggleAgent(option.value)">
                    {{ option.label }}
                </button>
            </div>
            <el-button class="send-btn" :disabled="!canSend" @click="onSend">
                <el-icon><Promotion /></el-icon>
            </el-button>
        </div>

        <el-dialog
            v-model="dialogVisible"
            title="上传文档"
            width="520px"
            :close-on-click-modal="!submitting"
            :close-on-press-escape="!submitting"
            append-to-body
            @close="onDialogClose">
            <el-upload
                ref="uploadRef"
                v-model:file-list="fileList"
                class="upload-box"
                drag
                :accept="ACCEPT_ATTR"
                :auto-upload="false"
                :limit="1"
                :multiple="false"
                :before-upload="onBeforeUpload"
                :on-exceed="onExceed"
                :on-change="onFileChange">
                <el-icon class="upload-box__icon"><UploadFilled /></el-icon>
                <div class="upload-box__text">将文件拖到此处，或 <em>点击选择文件</em></div>
                <template #tip>
                    <div class="upload-box__tip">仅支持 PDF / Word（doc、docx）/ TXT 文件</div>
                </template>
            </el-upload>

            <div class="upload-form">
                <span class="upload-form__label">文件类型</span>
                <el-select
                    v-model="selectedCategory"
                    placeholder="请选择文件类型"
                    class="upload-form__select">
                    <el-option
                        v-for="opt in docCategoryOptions"
                        :key="opt.value"
                        :label="opt.label"
                        :value="opt.value" />
                </el-select>
            </div>

            <template #footer>
                <el-button :disabled="submitting" @click="dialogVisible = false">取消</el-button>
                <el-button
                    type="primary"
                    :loading="submitting"
                    :disabled="!canSubmit"
                    @click="onSubmit">
                    提交
                </el-button>
            </template>
        </el-dialog>
    </section>
</template>

<style scoped lang="scss">
.chat-input {
    position: relative;
    background: #f4f5f7;
    border-top: 1px solid #d9dce1;
    padding: 12px 0;
    display: flex;
    justify-content: center;
}

.chat-input__field {
    width: min(1040px, calc(100vw - 560px));
    min-width: 560px;
}

:deep(.el-textarea__inner) {
    height: 130px !important;
    min-height: 92px !important;
    border-radius: 12px;
    background: #f7f8fb;
    border: 1px solid #d3d9e2;
    padding-right: 100px;
    font-size: 16px;
    line-height: 1.6;
}

.chat-input__actions {
    position: absolute;
    width: min(1040px, calc(100vw - 560px));
    min-width: 560px;
    pointer-events: none;
    height: 140px;
}

.agent-options {
    position: absolute;
    left: 72px;
    right: 58px;
    bottom: 12px;
    display: flex;
    gap: 12px;
    overflow-x: auto;
    pointer-events: all;
}

.agent-option {
    height: 38px;
    padding: 0 18px;
    border: none;
    border-radius: 8px;
    background: #dfe3ea;
    color: #ffffff;
    font-size: 15px;
    white-space: nowrap;
    cursor: pointer;

    &:disabled {
        cursor: not-allowed;
        opacity: 0.7;
    }
}

.agent-option--active {
    background: #f6c700;
    color: #ffffff;
}

.icon-btn,
.send-btn {
    position: absolute;
    bottom: 14px;
    width: 34px;
    height: 34px;
    border-radius: 50%;
    border: none;
    pointer-events: all;
}

.icon-btn {
    left: 12px;
    background: #e9ebf0;
    color: #596272;
}

.send-btn {
    right: 12px;
    background: #f6c700;
    color: #ffffff;

    &.is-disabled {
        background: #d1d5dc;
        color: #9ea6b3;
    }
}

.upload-box {
    width: 100%;
}

.upload-box__icon {
    font-size: 48px;
    color: #c0c4cc;
}

.upload-box__text {
    color: #606266;
    font-size: 14px;

    em {
        color: #f6c700;
        font-style: normal;
    }
}

.upload-box__tip {
    margin-top: 8px;
    color: #909399;
    font-size: 12px;
}

.upload-form {
    margin-top: 16px;
    display: flex;
    align-items: center;
    gap: 12px;
}

.upload-form__label {
    color: #303133;
    font-size: 14px;
    white-space: nowrap;
}

.upload-form__select {
    flex: 1;
}

@media (max-width: 1100px) {
    .chat-input__field,
    .chat-input__actions {
        width: calc(100vw - 130px);
        min-width: 0;
    }
}
</style>
