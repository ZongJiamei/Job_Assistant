<script setup lang="ts">
import { ElMessage, ElMessageBox } from 'element-plus'
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { createNote, deleteNote, getNote, listNotes, updateNote } from '@/api/notes'
import AppHeader from '@/components/layout/AppHeader.vue'
import SideBar from '@/components/layout/SideBar.vue'
import NotebookEditor from '@/components/notebook/NotebookEditor.vue'
import { tabs } from '@/composables/useRoomShell'
import type { Note } from '@/types/note'
import { renderMarkdownCached } from '@/utils/markdownUtil'

type EditableNote = Pick<Note, 'id' | 'title' | 'content'>

const DEFAULT_NOTE_CONTENT = '<p><br></p>'
const EMPTY_NOTE: EditableNote = {
    id: 0,
    title: '未命名笔记',
    content: '<p>请新建或选择一篇笔记...</p>',
}

type NoteSnapshot = {
    title: string
    content: string
}

const route = useRoute()
const router = useRouter()

// 顶部导航与当前激活笔记状态。
const activeTab = ref('notebook')
const noteList = ref<Note[]>([])
const activeNoteId = ref<number | null>(null)
const activeNote = ref<EditableNote | null>(null)
// 最近一次成功落库/加载的标题与内容，用来判断是否有未保存改动。
const originalNote = ref<NoteSnapshot | null>(null)
const loadingNotes = ref(false)
const savingNote = ref(false)
const notePage = ref(1)
const notePageSize = 20
const noteHasMore = ref(false)
let autoSaveTimer: ReturnType<typeof window.setTimeout> | null = null

watch(
    () => route.path,
    (path) => {
        const tab = tabs.find((item) => item.path === path)
        if (tab) activeTab.value = tab.key
    },
    { immediate: true },
)

const handleTabClick = async (tabKey: string) => {
    const selectedTab = tabs.find((tab) => tab.key === tabKey)
    if (!selectedTab) return
    activeTab.value = tabKey
    await router.push(selectedTab.path)
}

// 编辑器始终需要一份可渲染数据；尚未选中笔记时展示占位内容。
const currentNote = computed(() => activeNote.value ?? EMPTY_NOTE)

const hasUnsavedChanges = computed(() => {
    if (!activeNote.value || !originalNote.value) return false
    return (
        activeNote.value.title.trim() !== originalNote.value.title.trim() ||
        normalizeContent(activeNote.value.content) !== normalizeContent(originalNote.value.content)
    )
})

const normalizeContent = (value: string) => value.trim()

const looksLikeHtml = (value: string) => /<[a-z][\s\S]*>/i.test(value.trim())

// 历史 Markdown 笔记转成 HTML 后再交给富文本编辑器；已是 HTML 则原样展示。
const renderNoteContent = (note: Note) => {
    if (!note.content) return DEFAULT_NOTE_CONTENT
    if (looksLikeHtml(note.content)) return note.content
    return renderMarkdownCached(note.content, `note-${note.id}`)
}

const cacheOriginalNote = (note: EditableNote) => {
    originalNote.value = {
        title: note.title,
        content: note.content,
    }
}

// 把详情写入编辑态，并刷新“已保存快照”，避免刚加载就被当成脏数据。
const setActiveNote = (note: Note) => {
    const content = renderNoteContent(note)
    activeNoteId.value = note.id
    activeNote.value = {
        id: note.id,
        title: note.title,
        content,
    }
    cacheOriginalNote(activeNote.value)
}

const updateNoteListItem = (note: Note) => {
    const index = noteList.value.findIndex((item) => item.id === note.id)
    if (index >= 0) {
        noteList.value[index] = { ...noteList.value[index], ...note }
        return
    }
    noteList.value.unshift(note)
}

const clearAutoSaveTimer = () => {
    if (!autoSaveTimer) return
    window.clearTimeout(autoSaveTimer)
    autoSaveTimer = null
}

// silent=true 用于自动保存，成功时不弹提示。
const saveCurrentNote = async (silent = false) => {
    if (!activeNote.value || savingNote.value || !hasUnsavedChanges.value) return
    const title = activeNote.value.title.trim()
    if (!title) {
        if (!silent) ElMessage.warning('笔记标题不能为空')
        return
    }
    clearAutoSaveTimer()
    savingNote.value = true
    try {
        const note = await updateNote(activeNote.value.id, {
            title,
            content: activeNote.value.content || DEFAULT_NOTE_CONTENT,
        })
        updateNoteListItem(note)
        setActiveNote(note)
        if (!silent) ElMessage.success('笔记已保存')
    } finally {
        savingNote.value = false
    }
}

// 输入停顿 1 秒后再静默保存，避免每个按键都打接口。
const scheduleAutoSave = () => {
    clearAutoSaveTimer()
    if (!hasUnsavedChanges.value) return
    autoSaveTimer = window.setTimeout(() => {
        void saveCurrentNote(true)
    }, 3000)
}

// 切换/删除/离开前先把未保存改动刷出去，避免丢内容。
const flushAutoSave = async () => {
    clearAutoSaveTimer()
    await saveCurrentNote(true)
}

// 拉取单篇详情并设为当前编辑笔记。
const loadNoteDetail = async (noteId: number) => {
    const note = await getNote(noteId)
    setActiveNote(note)
    updateNoteListItem(note)
}

// 分页拉取笔记列表；reset=true 时走首屏/刷新。
const loadNotes = async (reset = false) => {
    if (loadingNotes.value) return
    loadingNotes.value = true
    try {
        if (reset) {
            noteList.value = []
            notePage.value = 1
        }
        const data = await listNotes({
            page: notePage.value,
            page_size: notePageSize,
        })
        noteList.value = reset ? data.notes : [...noteList.value, ...data.notes]
        noteHasMore.value = data.has_more
        notePage.value += 1
        const first = noteList.value[0]
        if (!activeNoteId.value && first) {
            await loadNoteDetail(first.id)
        }
        if (reset && !first) {
            activeNoteId.value = null
            activeNote.value = null
            originalNote.value = null
        }
    } finally {
        loadingNotes.value = false
    }
}

// 新建笔记：先保存当前篇，创建成功后自动切过去。
const createNewNote = async () => {
    await flushAutoSave()
    try {
        const promptResult = (await ElMessageBox.prompt('请输入笔记主题标题', '新建笔记', {
            inputValue: '新笔记',
            inputPattern: /.+/,
            inputErrorMessage: '标题不能为空',
        })) as { value: string }
        const note = await createNote({
            title: promptResult.value.trim(),
            content: DEFAULT_NOTE_CONTENT,
        })
        updateNoteListItem(note)
        setActiveNote(note)
        ElMessage.success('笔记已创建')
    } catch {
        // 用户取消时不提示
    }
}

// 切换笔记前先落盘当前篇，避免未保存内容丢失。
const handleNoteClick = async (id: number | string) => {
    const noteId = Number(id)
    if (Number.isNaN(noteId) || noteId === activeNoteId.value) return
    await flushAutoSave()
    await loadNoteDetail(noteId)
}

const editNoteTitle = async (id: number | string) => {
    const noteId = Number(id)
    const target = noteList.value.find((item) => item.id === noteId)
    if (!target) return
    try {
        const promptResult = (await ElMessageBox.prompt('请输入新的笔记标题', '编辑标题', {
            inputValue: target.title,
            inputPattern: /.+/,
            inputErrorMessage: '标题不能为空',
        })) as { value: string }
        const note = await updateNote(noteId, { title: promptResult.value.trim() })
        updateNoteListItem(note)
        if (activeNoteId.value === noteId) {
            setActiveNote(note)
        }
        ElMessage.success('笔记标题已更新')
    } catch {
        // 用户取消时不提示
    }
}

// 删除笔记；若删的是当前篇，自动切到列表下一条。
const removeNote = async (id: number | string) => {
    const noteId = Number(id)
    const target = noteList.value.find((item) => item.id === noteId)
    if (!target) return
    try {
        if (activeNoteId.value !== noteId) {
            await flushAutoSave()
        }
        await ElMessageBox.confirm(`确认删除笔记「${target.title}」吗？`, '删除笔记', {
            type: 'warning',
        })
        await deleteNote(noteId)
        noteList.value = noteList.value.filter((item) => item.id !== noteId)
        if (activeNoteId.value === noteId) {
            const next = noteList.value[0]
            activeNoteId.value = null
            activeNote.value = null
            originalNote.value = null
            if (next) await loadNoteDetail(next.id)
        }
        ElMessage.success('笔记已删除')
    } catch {
        // 用户取消时不提示
    }
}

const updateNoteTitle = (value: string) => {
    if (!activeNote.value) return
    activeNote.value.title = value || '未命名笔记'
    const note = noteList.value.find((item) => item.id === activeNote.value?.id)
    if (note) note.title = activeNote.value.title
    scheduleAutoSave()
}

const updateNoteContent = (value: string) => {
    if (activeNote.value) {
        activeNote.value.content = value
        scheduleAutoSave()
    }
}

onMounted(async () => {
    await loadNotes(true)
    while (noteHasMore.value && noteList.value.length < 500) {
        await loadNotes(false)
    }
})

onBeforeUnmount(() => {
    clearAutoSaveTimer()
})
</script>

<template>
    <div class="notebook-room">
        <AppHeader :tabs="tabs" :active-tab="activeTab" @tab-click="handleTabClick" />
        <div class="notebook-room__content">
            <SideBar
                :sessions="noteList"
                :active-session-id="activeNoteId ?? ''"
                create-text="新建笔记"
                section-title="笔记列表"
                @create-session="createNewNote"
                @session-click="handleNoteClick"
                @edit-session="editNoteTitle"
                @remove-session="removeNote" />
            <!-- noteId 变化时编辑器会清空撤销栈，避免撤回到上一篇笔记。 -->
            <NotebookEditor
                :note-id="currentNote.id"
                :title="currentNote.title"
                :content="currentNote.content"
                :saving="savingNote"
                @update-title="updateNoteTitle"
                @update-content="updateNoteContent"
                @save="saveCurrentNote(false)" />
        </div>
    </div>
</template>

<style scoped lang="scss">
.notebook-room {
    width: 100%;
    height: 100vh;
    display: flex;
    flex-direction: column;
}

.notebook-room__content {
    flex: 1;
    min-height: 0;
    display: flex;
}
</style>
