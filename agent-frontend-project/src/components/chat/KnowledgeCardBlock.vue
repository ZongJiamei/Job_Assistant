<script setup lang="ts">
import { computed, ref } from 'vue'
import type { MessageSegment } from '@/types/chat'

const props = defineProps<{
  title?: string
  segments: MessageSegment[]
}>()

const audioLoadError = ref(false)

const title = computed(() => props.title?.trim() || '知识卡')
const image = computed(() => props.segments.find((item) => item.type === 'image'))
const audio = computed(() => props.segments.find((item) => item.type === 'audio'))
const previewList = computed(() => (image.value?.url ? [image.value.url] : []))
</script>

<template>
  <div class="knowledge-card">
    <p class="knowledge-card__label">知识卡</p>
    <h3 class="knowledge-card__title">{{ title }}</h3>

    <el-image
      v-if="image?.url"
      class="knowledge-card__image"
      :src="image.url"
      :preview-src-list="previewList"
      :alt="title"
      fit="contain"
      preview-teleported
      hide-on-click-modal
      show-progress
    >
      <template #error>
        <p class="knowledge-card__hint">知识卡图片暂不可用</p>
      </template>
    </el-image>
    <p v-else class="knowledge-card__hint">知识卡图片暂不可用</p>

    <div class="knowledge-card__audio">
      <p class="knowledge-card__audio-label">播客讲解</p>
      <audio
        v-if="audio?.url && !audioLoadError"
        class="knowledge-card__player"
        :src="audio.url"
        controls
        @error="audioLoadError = true"
      />
      <p v-else class="knowledge-card__hint">播客音频暂不可用</p>
    </div>
  </div>
</template>

<style scoped lang="scss">
.knowledge-card {
  margin-top: 4px;
}

.knowledge-card__label {
  margin: 0;
  font-size: 12px;
  letter-spacing: 0.08em;
  color: #7b8290;
}

.knowledge-card__title {
  margin: 4px 0 12px;
  font-size: 18px;
  font-weight: 600;
  line-height: 1.4;
  color: #2f3642;
}

.knowledge-card__image {
  width: min(360px, 100%);
  height: min(640px, 70vh);
  border-radius: 12px;
  border: 1px solid #dfe5ef;
  background: #fff;
  cursor: zoom-in;
}

.knowledge-card__audio {
  margin-top: 14px;
}

.knowledge-card__audio-label {
  margin: 0 0 6px;
  font-size: 13px;
  color: #526173;
}

.knowledge-card__player {
  width: min(420px, 100%);
}

.knowledge-card__hint {
  margin: 6px 0 0;
  color: #bf5b48;
  font-size: 12px;
}
</style>
