<script setup lang="ts">
import ChatInput from './ChatInput.vue'
import MessageList from './MessageList.vue'
import type { AgentOption, ChatSendPayload, UiMessage } from '@/types/chat'

defineProps<{
  messages: UiMessage[]
  hasMore?: boolean
  loadingMore?: boolean
  disabled?: boolean
  agentOptions?: AgentOption[]
  agentStorageKey?: string
}>()

const emit = defineEmits<{
  send: [payload: ChatSendPayload]
  attach: []
  loadMore: []
  openInterview: [interviewId: number]
  quizSubmitted: []
}>()
</script>

<template>
  <main class="chat-window">
    <MessageList
      :messages="messages"
      :has-more="hasMore"
      :loading-more="loadingMore"
      @load-more="emit('loadMore')"
      @open-interview="emit('openInterview', $event)"
      @quiz-submitted="emit('quizSubmitted')"
    />
    <ChatInput
      :disabled="disabled"
      :agent-options="agentOptions"
      :agent-storage-key="agentStorageKey"
      @send="emit('send', $event)"
      @attach="emit('attach')" />
  </main>
</template>

<style scoped lang="scss">
.chat-window {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}
</style>
