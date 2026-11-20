<script setup lang="ts">
import { computed, inject, onMounted, ref, type Ref } from 'vue'
import { ElLoading, ElMessage } from 'element-plus'
import { submitLearningWorkflowAnswers } from '@/api/learningWorkflow'
import type { LearningQuizPayload, LearningQuizQuestion, UiMessage } from '@/types/chat'

const props = defineProps<{
  message: UiMessage
}>()

const emit = defineEmits<{
  submitted: []
}>()

// 控制弹窗、提交状态和用户答案缓存
const dialogVisible = ref(false)
const submitting = ref(false)
const answers = ref<Record<string, unknown>>({})
const pendingAutoOpenRunId = inject<Ref<string | null>>('pendingAutoOpenQuizRunId', ref(null))

// 从消息载荷中提取测评数据，runId 兜底取 requestId 前缀
const payload = computed(() => props.message.responsePayload as LearningQuizPayload | undefined)
const quiz = computed(() => payload.value?.quiz)
const questions = computed(() => quiz.value?.questions ?? [])
const runId = computed(() => payload.value?.run_id || props.message.requestId?.split(':')[0] || '')

// 统一生成题目标题，包含序号和可选分值
const questionTitle = (question: LearningQuizQuestion, index: number) => {
  const points = typeof question.points === 'number' ? `（${question.points}分）` : ''
  return `${index + 1}. ${question.stem}${points}`
}

const isEmptyAnswer = (value: unknown) => {
  if (Array.isArray(value)) return value.length === 0
  return String(value ?? '').trim().length === 0
}

// 根据题型初始化答案：多选为空数组，其余为空字符串
const initAnswers = () => {
  const next: Record<string, unknown> = {}
  questions.value.forEach((question) => {
    next[question.id] = question.type === 'checkbox' ? [] : ''
  })
  answers.value = next
}

// 提交前检查所有必答题是否已填写
const validateAnswers = () => {
  const missing = questions.value.find((question) => question.required !== false && isEmptyAnswer(answers.value[question.id]))
  if (missing) {
    ElMessage.warning('请先完成所有必答题')
    return false
  }
  return true
}

const submitAnswers = async () => {
  if (!runId.value || submitting.value) return
  if (!validateAnswers()) return

  // 防止重复提交，并在评分生成期间展示全屏加载
  submitting.value = true
  const loading = ElLoading.service({
    lock: true,
    text: '正在提交答案并生成评分，请稍候...',
    background: 'rgba(255, 255, 255, 0.6)',
  })
  try {
    const submittedAnswers = questions.value.map((question) => ({
      question_id: question.id,
      value: answers.value[question.id],
    }))

    await submitLearningWorkflowAnswers(runId.value, submittedAnswers)
    ElMessage.success('答案提交成功，评分已生成')
    dialogVisible.value = false
    emit('submitted')
  } catch (error) {
    const message = error instanceof Error ? error.message : '提交失败，请稍后重试'
    ElMessage.error(message)
  } finally {
    loading.close()
    submitting.value = false
  }
}

onMounted(() => {
  initAnswers()
  // 仅本轮出题刚返回时自动打开；历史消息回显走手动入口。
  if (runId.value && pendingAutoOpenRunId.value === runId.value) {
    dialogVisible.value = true
    pendingAutoOpenRunId.value = null
  }
})
</script>

<template>
  <div class="learning-quiz">
    <button type="button" class="learning-quiz__entry" @click="dialogVisible = true">
      查看并填写测评题目
    </button>

    <el-dialog
      v-model="dialogVisible"
      :title="quiz?.title || '学习测评'"
      width="720px"
      append-to-body
      :close-on-click-modal="!submitting"
      :close-on-press-escape="!submitting">
      <p v-if="quiz?.description" class="learning-quiz__desc">{{ quiz.description }}</p>

      <el-form label-position="top" class="learning-quiz__form">
        <el-form-item
          v-for="(question, index) in questions"
          :key="question.id"
          :label="questionTitle(question, index)">
          <!-- 单选题 -->
          <el-radio-group v-if="question.type === 'radio'" v-model="answers[question.id]">
            <el-radio
              v-for="option in question.options"
              :key="option.value"
              :value="option.value">
              {{ option.label }}
            </el-radio>
          </el-radio-group>

          <!-- 多选题 -->
          <el-checkbox-group v-else-if="question.type === 'checkbox'" v-model="answers[question.id]">
            <el-checkbox
              v-for="option in question.options"
              :key="option.value"
              :value="option.value">
              {{ option.label }}
            </el-checkbox>
          </el-checkbox-group>

          <!-- 默认按主观题处理 -->
          <el-input
            v-else
            v-model="answers[question.id]"
            type="textarea"
            :rows="4"
            placeholder="请输入你的答案" />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button :disabled="submitting" @click="dialogVisible = false">稍后填写</el-button>
        <el-button type="primary" :loading="submitting" @click="submitAnswers">提交答案</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped lang="scss">
.learning-quiz {
  margin-top: 12px;
}

.learning-quiz__entry {
  border: none;
  border-radius: 8px;
  padding: 8px 14px;
  background: #f6c700;
  color: #ffffff;
  cursor: pointer;
  font-size: 14px;
}

.learning-quiz__desc {
  margin: 0 0 16px;
  color: #606266;
  line-height: 1.6;
}

.learning-quiz__form {
  max-height: 58vh;
  overflow-y: auto;
  padding-right: 8px;
}

:deep(.el-radio),
:deep(.el-checkbox) {
  display: flex;
  height: auto;
  margin-bottom: 8px;
  white-space: normal;
}
</style>
