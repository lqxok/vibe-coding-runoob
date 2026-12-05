<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import DOMPurify from 'dompurify'
import { marked } from 'marked'
import { API_BASE_URL, apiFetch } from '../utils/api'
import { formatDueDate } from '../utils/dateFormat'
import type { Task } from '../types/task'

type ProposedTask = {
  title: string
  description: string
  priority: 'low' | 'medium' | 'high'
  dueDate: string | null
}

type PendingAction =
  | { type: 'create_tasks'; tasks: ProposedTask[] }
  | {
      type: 'update_task'
      task_id: string
      updates: {
        title?: string
        status?: 'todo' | 'in-progress' | 'done'
        priority?: 'low' | 'medium' | 'high'
        dueDate?: string | null
      }
    }
  | { type: 'delete_task'; task_id: string }

type ChatEntry = {
  role: 'user' | 'assistant'
  content: string
  imagePreview?: string
  hasImage?: boolean
  pendingActions?: PendingAction[]
  actionState?: 'pending' | 'confirming' | 'confirmed' | 'cancelled'
}

type AgentReply = {
  reply: string
  pending_actions: PendingAction[]
}

type AgentConfirmationReply = {
  approved: boolean
  tasks: Task[]
}

type AgentHistoryReply = {
  messages: Array<{
    role: ChatEntry['role']
    content: string
    has_image?: boolean
    pendingActions?: PendingAction[]
    actionState?: ChatEntry['actionState']
  }>
  pending_actions: PendingAction[]
}

const THREAD_STORAGE_KEY = 'vibe-coding-runoob-agent-thread'
const IMAGE_ONLY_PROMPT =
  '请提取这张图片中的待办事项、截止时间和关键信息，并生成待确认的创建任务方案。'

const emit = defineEmits<{
  'tasks-updated': [tasks: Task[]]
}>()

const isOpen = ref(false)
const isSending = ref(false)
const isLoadingHistory = ref(false)
const isProcessingImage = ref(false)
const isMobileViewport = ref(false)
const threadId = ref('')
const input = ref('')
const pendingImage = ref<{ dataUrl: string } | null>(null)
const errorMessage = ref('')
const messages = ref<ChatEntry[]>([])
const messageList = ref<HTMLElement | null>(null)
const imageInput = ref<HTMLInputElement | null>(null)
const assistantButton = ref<HTMLButtonElement | null>(null)
const assistantPanel = ref<HTMLDivElement | null>(null)
const buttonPosition = ref<{ x: number; y: number } | null>(null)
const panelPosition = ref<{ x: number; y: number } | null>(null)
const suppressButtonClick = ref(false)
let viewportCorrectionTimer = 0
let elementResizeObserver: ResizeObserver | null = null

type DragTarget = 'button' | 'panel'

type DragState = {
  pointerId: number
  target: DragTarget
  captureElement: HTMLElement
  startX: number
  startY: number
  originX: number
  originY: number
  width: number
  height: number
  moved: boolean
}

const dragState = ref<DragState | null>(null)

function clampPosition(
  position: { x: number; y: number },
  width: number,
  height: number,
) {
  const horizontalMargin = Math.min(12, Math.max(0, (window.innerWidth - width) / 2))
  const verticalMargin = Math.min(12, Math.max(0, (window.innerHeight - height) / 2))
  return {
    x: Math.min(
      Math.max(horizontalMargin, position.x),
      Math.max(horizontalMargin, window.innerWidth - width - horizontalMargin),
    ),
    y: Math.min(
      Math.max(verticalMargin, position.y),
      Math.max(verticalMargin, window.innerHeight - height - verticalMargin),
    ),
  }
}

function correctPositions() {
  if (assistantButton.value) {
    const rect = assistantButton.value.getBoundingClientRect()
    buttonPosition.value = clampPosition(
      buttonPosition.value ?? { x: rect.left, y: rect.top },
      rect.width,
      rect.height,
    )
  }
  if (panelPosition.value && assistantPanel.value) {
    const rect = assistantPanel.value.getBoundingClientRect()
    panelPosition.value = clampPosition(panelPosition.value, rect.width, rect.height)
  }
}

function startDrag(event: PointerEvent, target: DragTarget) {
  if (event.pointerType === 'mouse' && event.button !== 0) {
    return
  }

  const captureElement = event.currentTarget
  const element = target === 'button' ? assistantButton.value : assistantPanel.value
  if (!(captureElement instanceof HTMLElement) || !element) {
    return
  }

  const rect = element.getBoundingClientRect()
  captureElement.setPointerCapture(event.pointerId)
  dragState.value = {
    pointerId: event.pointerId,
    target,
    captureElement,
    startX: event.clientX,
    startY: event.clientY,
    originX: rect.left,
    originY: rect.top,
    width: rect.width,
    height: rect.height,
    moved: false,
  }
}

function moveDrag(event: PointerEvent) {
  const drag = dragState.value
  if (!drag || drag.pointerId !== event.pointerId) {
    return
  }

  const deltaX = event.clientX - drag.startX
  const deltaY = event.clientY - drag.startY
  if (!drag.moved && Math.hypot(deltaX, deltaY) < 5) {
    return
  }

  drag.moved = true
  const position = clampPosition(
    { x: drag.originX + deltaX, y: drag.originY + deltaY },
    drag.width,
    drag.height,
  )

  if (drag.target === 'button') {
    buttonPosition.value = position
  } else {
    panelPosition.value = position
  }
}

function endDrag(event: PointerEvent) {
  const drag = dragState.value
  if (!drag || drag.pointerId !== event.pointerId) {
    return
  }

  if (drag.target === 'button' && drag.moved) {
    suppressButtonClick.value = true
    window.setTimeout(() => {
      suppressButtonClick.value = false
    }, 0)
  }
  dragState.value = null
}

function handleFloatingButtonClick(event: MouseEvent) {
  if (suppressButtonClick.value) {
    event.preventDefault()
    event.stopPropagation()
    suppressButtonClick.value = false
    return
  }
  isOpen.value = !isOpen.value
}

function handleResize() {
  const wasMobile = isMobileViewport.value
  isMobileViewport.value = window.innerWidth < 640
  if (isMobileViewport.value && !wasMobile) {
    panelPosition.value = null
  }
  void nextTick().then(() => {
    window.requestAnimationFrame(() => {
      window.requestAnimationFrame(correctPositions)
    })
  })
  window.clearTimeout(viewportCorrectionTimer)
  viewportCorrectionTimer = window.setTimeout(correctPositions, 150)
}

function createThreadId(): string {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID()
  }
  return `${Date.now()}-${Math.random().toString(36).slice(2)}`
}

function persistThreadId(value: string) {
  try {
    window.localStorage.setItem(THREAD_STORAGE_KEY, value)
  } catch {
    errorMessage.value = '无法保存当前对话 ID；本次页面中的对话仍可继续。'
  }
}

function initializeThreadId() {
  try {
    const savedThreadId = window.localStorage.getItem(THREAD_STORAGE_KEY)
    if (savedThreadId && savedThreadId.length <= 128) {
      threadId.value = savedThreadId
      return
    }
  } catch {
    errorMessage.value = '无法读取已保存的对话 ID；已创建临时对话。'
  }

  threadId.value = createThreadId()
  persistThreadId(threadId.value)
}

function hasPendingApproval(): boolean {
  return messages.value.some(
    (entry) => entry.actionState === 'pending' || entry.actionState === 'confirming',
  )
}

async function restoreHistory() {
  if (!threadId.value) {
    return
  }

  isLoadingHistory.value = true
  try {
    const response = await apiFetch(
      `${API_BASE_URL}/api/agent/history?thread_id=${encodeURIComponent(threadId.value)}`,
    )
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`)
    }

    const history = (await response.json()) as AgentHistoryReply
    messages.value = history.messages.map((entry) => ({
      role: entry.role,
      content: entry.content,
      hasImage: entry.has_image,
      pendingActions: entry.pendingActions,
      actionState: entry.actionState,
    }))
    if (history.pending_actions.length > 0) {
      const lastAssistant = [...messages.value]
        .reverse()
        .find((entry) => entry.role === 'assistant')
      if (lastAssistant) {
        lastAssistant.pendingActions = history.pending_actions
        lastAssistant.actionState = 'pending'
      }
    }
  } catch (error) {
    errorMessage.value = `恢复历史对话失败：${error instanceof Error ? error.message : '请求失败'}`
  } finally {
    isLoadingHistory.value = false
  }
}

watch(
  [messages, isOpen, isSending],
  async () => {
    await nextTick()
    if (messageList.value) {
      messageList.value.scrollTop = messageList.value.scrollHeight
    }
    correctPositions()
  },
  { deep: true },
)

watch(
  assistantPanel,
  (panel, previousPanel) => {
    if (previousPanel) {
      elementResizeObserver?.unobserve(previousPanel)
    }
    if (panel) {
      elementResizeObserver?.observe(panel)
    }
  },
  { flush: 'post' },
)

onMounted(() => {
  initializeThreadId()
  void restoreHistory()
  elementResizeObserver = new ResizeObserver(correctPositions)
  if (assistantButton.value) {
    elementResizeObserver.observe(assistantButton.value)
  }
  if (assistantPanel.value) {
    elementResizeObserver.observe(assistantPanel.value)
  }
  window.addEventListener('resize', handleResize)
  window.visualViewport?.addEventListener('resize', handleResize)
  window.visualViewport?.addEventListener('scroll', handleResize)
  handleResize()
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  window.visualViewport?.removeEventListener('resize', handleResize)
  window.visualViewport?.removeEventListener('scroll', handleResize)
  window.clearTimeout(viewportCorrectionTimer)
  elementResizeObserver?.disconnect()
})

function renderMarkdown(content: string): string {
  const html = marked.parse(content, { async: false, breaks: true })
  return DOMPurify.sanitize(html, {
    USE_PROFILES: { html: true },
    FORBID_TAGS: ['img'],
  })
}

async function prepareImage(file: File) {
  if (!file.type.startsWith('image/')) {
    errorMessage.value = '请选择图片文件。'
    return
  }

  isProcessingImage.value = true
  errorMessage.value = ''
  const objectUrl = URL.createObjectURL(file)
  try {
    const image = new Image()
    await new Promise<void>((resolve, reject) => {
      image.onload = () => resolve()
      image.onerror = () => reject(new Error('无法读取所选图片。'))
      image.src = objectUrl
    })

    if (!image.naturalWidth || !image.naturalHeight) {
      throw new Error('图片尺寸无效。')
    }

    const scale = Math.min(1, 1280 / Math.max(image.naturalWidth, image.naturalHeight))
    const canvas = document.createElement('canvas')
    canvas.width = Math.max(1, Math.round(image.naturalWidth * scale))
    canvas.height = Math.max(1, Math.round(image.naturalHeight * scale))
    const context = canvas.getContext('2d')
    if (!context) {
      throw new Error('浏览器无法处理这张图片。')
    }

    context.drawImage(image, 0, 0, canvas.width, canvas.height)
    pendingImage.value = { dataUrl: canvas.toDataURL('image/jpeg', 0.8) }
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '图片处理失败。'
  } finally {
    URL.revokeObjectURL(objectUrl)
    isProcessingImage.value = false
  }
}

function handleImageSelection(event: Event) {
  const target = event.currentTarget
  if (!(target instanceof HTMLInputElement)) {
    return
  }
  const file = target.files?.[0]
  target.value = ''
  if (file) {
    void prepareImage(file)
  }
}

function handlePaste(event: ClipboardEvent) {
  const imageItem = Array.from(event.clipboardData?.items ?? []).find((item) =>
    item.type.startsWith('image/'),
  )
  const file = imageItem?.getAsFile()
  if (file) {
    event.preventDefault()
    void prepareImage(file)
  }
}

async function sendMessage() {
  const message = input.value.trim()
  const image = pendingImage.value
  if (
    (!message && !image) ||
    isSending.value ||
    isLoadingHistory.value ||
    isProcessingImage.value ||
    hasPendingApproval()
  ) {
    return
  }

  if (!threadId.value) {
    initializeThreadId()
  }
  messages.value.push({
    role: 'user',
    content: message || IMAGE_ONLY_PROMPT,
    imagePreview: image?.dataUrl,
  })
  input.value = ''
  pendingImage.value = null
  isSending.value = true
  errorMessage.value = ''

  try {
    const response = await apiFetch(`${API_BASE_URL}/api/agent/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        message,
        thread_id: threadId.value,
        image_base64: image?.dataUrl,
      }),
    })
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`)
    }

    const result = (await response.json()) as AgentReply
    messages.value.push({
      role: 'assistant',
      content: result.reply,
      pendingActions: result.pending_actions,
      actionState: result.pending_actions.length > 0 ? 'pending' : undefined,
    })
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '请求失败'
  } finally {
    isSending.value = false
  }
}

async function confirmActions(entry: ChatEntry) {
  if (!entry.pendingActions?.length || entry.actionState !== 'pending') {
    return
  }

  entry.actionState = 'confirming'
  errorMessage.value = ''
  try {
    const result = await resumeConfirmation(threadId.value, true)
    if (!result.approved) {
      throw new Error('操作未获批准')
    }
    entry.actionState = 'confirmed'
    emit('tasks-updated', result.tasks)
  } catch (error) {
    entry.actionState = 'pending'
    errorMessage.value = error instanceof Error ? error.message : '确认操作失败'
  }
}

async function resumeConfirmation(sessionId: string, approved: boolean) {
  const response = await apiFetch(`${API_BASE_URL}/api/agent/confirm`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ thread_id: sessionId, approved }),
  })
  if (!response.ok) {
    throw new Error(`HTTP ${response.status}`)
  }
  return (await response.json()) as AgentConfirmationReply
}

async function cancelActions(entry: ChatEntry) {
  if (entry.actionState !== 'pending') {
    return
  }
  entry.actionState = 'confirming'
  errorMessage.value = ''
  try {
    await resumeConfirmation(threadId.value, false)
    entry.actionState = 'cancelled'
  } catch (error) {
    entry.actionState = 'pending'
    errorMessage.value = error instanceof Error ? error.message : '取消操作失败'
  }
}

async function startNewConversation() {
  if (
    isSending.value ||
    isLoadingHistory.value ||
    messages.value.some((entry) => entry.actionState === 'confirming')
  ) {
    return
  }

  errorMessage.value = ''
  const pendingEntry = messages.value.find((entry) => entry.actionState === 'pending')
  if (pendingEntry) {
    pendingEntry.actionState = 'confirming'
    try {
      await resumeConfirmation(threadId.value, false)
    } catch (error) {
      pendingEntry.actionState = 'pending'
      errorMessage.value = error instanceof Error ? error.message : '取消操作失败'
      return
    }
  }

  threadId.value = createThreadId()
  persistThreadId(threadId.value)
  messages.value = []
  input.value = ''
}

function actionTitle(action: PendingAction): string {
  if (action.type === 'create_tasks') {
    return `创建 ${action.tasks.length} 个任务`
  }
  if (action.type === 'update_task') {
    return `更新任务 ${action.task_id}`
  }
  return `删除任务 ${action.task_id}`
}

function actionDetails(action: PendingAction): string[] {
  const priorityLabels: Record<string, string> = { low: '低', medium: '中', high: '高' }
  const statusLabels: Record<string, string> = {
    todo: '待办',
    'in-progress': '进行中',
    done: '已完成',
  }

  if (action.type === 'create_tasks') {
    return action.tasks.flatMap((task) => [
      `任务：${task.title} · 优先级：${priorityLabels[task.priority]} · 截止：${task.dueDate ? formatDueDate(task.dueDate) : '未设置'}`,
      ...(task.description ? [`描述：${task.description}`] : []),
    ])
  }
  if (action.type === 'delete_task') {
    return []
  }

  return Object.entries(action.updates)
    .filter(([, value]) => value !== null && value !== '不设置')
    .map(([field, value]) => {
      const labels: Record<string, string> = {
        title: '标题',
        status: '状态',
        priority: '优先级',
        dueDate: '截止日期',
      }
      const displayValue =
        field === 'status'
          ? statusLabels[String(value)] ?? String(value)
          : field === 'priority'
            ? priorityLabels[String(value)] ?? String(value)
            : field === 'dueDate'
              ? formatDueDate(String(value))
            : String(value)
      return `${labels[field] ?? field}：${displayValue}`
    })
}
</script>

<template>
  <section class="pointer-events-none fixed inset-0 z-50">
    <div
      v-if="isOpen"
      ref="assistantPanel"
      class="pointer-events-auto fixed flex min-h-0 flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl dark:border-slate-700 dark:bg-slate-900"
      :class="[
        isMobileViewport
          ? 'bottom-3 left-3 right-3 top-auto h-[75vh] w-[calc(100vw-24px)] max-h-[calc(100dvh-24px)]'
          : 'w-[calc(100vw-2rem)] max-h-[min(42rem,calc(100dvh-6rem))] sm:w-[26rem]',
        panelPosition
          ? 'left-0 top-0 right-auto bottom-auto'
          : isMobileViewport
            ? ''
            : 'bottom-20 right-4 sm:bottom-24 sm:right-6',
      ]"
      :style="panelPosition ? { left: `${panelPosition.x}px`, top: `${panelPosition.y}px` } : undefined"
      aria-label="AI 任务助手"
    >
      <header
        class="flex cursor-move select-none touch-none items-center justify-between border-b border-slate-200 px-4 py-3 dark:border-slate-800"
        @pointerdown="startDrag($event, 'panel')"
        @pointermove="moveDrag"
        @pointerup="endDrag"
        @pointercancel="endDrag"
      >
        <div>
          <h2 class="font-semibold text-slate-900 dark:text-slate-100">AI 任务助手</h2>
          <p class="text-xs text-slate-500 dark:text-slate-400">任务变更会先等待你的确认</p>
        </div>
        <div class="flex items-center gap-1">
          <button
            type="button"
            class="pointer-events-auto min-h-11 rounded-lg px-2 text-sm font-medium text-indigo-700 hover:bg-indigo-50 disabled:opacity-50 dark:text-indigo-300 dark:hover:bg-slate-800"
            :disabled="isSending || isLoadingHistory || messages.some((entry) => entry.actionState === 'confirming')"
            @pointerdown.stop
            @click="startNewConversation"
          >
            新对话
          </button>
          <button
            type="button"
            class="pointer-events-auto flex size-11 items-center justify-center rounded-lg text-xl text-slate-500 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-slate-800"
            aria-label="关闭 AI 助手"
            @pointerdown.stop
            @click="isOpen = false"
          >
            ×
          </button>
        </div>
      </header>

      <div ref="messageList" class="min-h-0 flex-1 space-y-4 overflow-y-auto p-4">
        <p v-if="isLoadingHistory" class="py-8 text-center text-sm leading-6 text-slate-500 dark:text-slate-400">
          正在恢复历史对话…
        </p>
        <p v-else-if="messages.length === 0" class="py-8 text-center text-sm leading-6 text-slate-500 dark:text-slate-400">
          可以让我查看任务、创建待办，或调整现有任务。
        </p>
        <article
          v-for="(entry, index) in messages"
          :key="index"
          class="max-w-[92%] rounded-2xl px-3.5 py-3 text-sm leading-6"
          :class="
            entry.role === 'user'
              ? 'ml-auto bg-indigo-600 text-white'
              : 'bg-slate-100 text-slate-800 dark:bg-slate-800 dark:text-slate-200'
          "
        >
          <div
            v-if="entry.role === 'user' && entry.imagePreview"
            class="mb-2 overflow-hidden rounded-lg"
          >
            <img :src="entry.imagePreview" alt="已发送的待办截图" class="max-h-48 max-w-full object-contain" />
          </div>
          <p
            v-else-if="entry.role === 'user' && entry.hasImage"
            class="mb-2 rounded-lg bg-white/15 px-2 py-1 text-xs"
          >
            已附带图片
          </p>
          <p v-if="entry.role === 'user'" class="whitespace-pre-wrap">{{ entry.content }}</p>
          <div v-else class="agent-markdown break-words" v-html="renderMarkdown(entry.content)"></div>

          <div
            v-if="entry.pendingActions?.length"
            class="mt-3 space-y-3 rounded-xl border border-indigo-200 bg-white p-3 text-slate-800 dark:border-indigo-900 dark:bg-slate-950 dark:text-slate-200"
          >
            <div>
              <p class="text-xs font-semibold uppercase tracking-wide text-indigo-700 dark:text-indigo-300">
                操作预览
              </p>
              <ul class="mt-2 space-y-3">
                <li v-for="(action, actionIndex) in entry.pendingActions" :key="actionIndex">
                  <p class="font-medium">{{ actionTitle(action) }}</p>
                  <ul v-if="actionDetails(action).length" class="mt-1 list-disc space-y-1 pl-5 text-xs leading-5 text-slate-600 dark:text-slate-400">
                    <li v-for="detail in actionDetails(action)" :key="detail">{{ detail }}</li>
                  </ul>
                </li>
              </ul>
            </div>

            <div v-if="entry.actionState === 'pending' || entry.actionState === 'confirming'" class="flex gap-2">
              <button
                type="button"
                class="min-h-11 flex-1 rounded-lg bg-indigo-600 px-3 text-xs font-semibold text-white transition hover:bg-indigo-700 disabled:opacity-60"
                :disabled="entry.actionState === 'confirming'"
                @click="confirmActions(entry)"
              >
                {{ entry.actionState === 'confirming' ? '处理中…' : '确认执行' }}
              </button>
              <button
                type="button"
                class="min-h-11 rounded-lg px-3 text-xs font-medium text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
                :disabled="entry.actionState === 'confirming'"
                @click="cancelActions(entry)"
              >
                取消
              </button>
            </div>
            <p v-else-if="entry.actionState === 'confirmed'" class="text-xs font-medium text-emerald-700 dark:text-emerald-300">
              已执行，任务列表已刷新。
            </p>
            <p v-else-if="entry.actionState === 'cancelled'" class="text-xs text-slate-500 dark:text-slate-400">
              已取消，未修改任务。
            </p>
          </div>
        </article>
        <p v-if="isSending" class="text-sm text-slate-500 dark:text-slate-400">正在思考…</p>
      </div>

      <p v-if="errorMessage" class="mx-4 mb-2 rounded-lg bg-rose-50 px-3 py-2 text-sm text-rose-700 dark:bg-rose-950/50 dark:text-rose-300" role="alert">
        请求失败：{{ errorMessage }}
      </p>

      <form class="border-t border-slate-200 p-3 dark:border-slate-800" @submit.prevent="sendMessage">
        <label for="agent-message" class="sr-only">发送消息给 AI 助手</label>
        <div
          v-if="pendingImage"
          class="mb-3 inline-flex items-start gap-2 rounded-xl border border-slate-200 bg-slate-50 p-2 dark:border-slate-700 dark:bg-slate-800"
        >
          <img :src="pendingImage.dataUrl" alt="待发送图片预览" class="h-16 w-16 rounded-lg object-cover" />
          <button
            type="button"
            class="flex size-11 items-center justify-center rounded-lg text-lg text-slate-500 hover:bg-slate-200 dark:text-slate-300 dark:hover:bg-slate-700"
            aria-label="移除待发送图片"
            @click="pendingImage = null"
          >
            ×
          </button>
        </div>
        <input
          ref="imageInput"
          type="file"
          accept="image/*"
          class="hidden"
          @change="handleImageSelection"
        />
        <div class="flex items-end gap-2">
          <button
            type="button"
            class="flex size-11 shrink-0 items-center justify-center rounded-xl border border-slate-300 text-slate-600 transition hover:bg-slate-100 disabled:opacity-50 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
            aria-label="选择截图或图片"
            title="选择截图或图片"
            :disabled="isSending || isLoadingHistory || isProcessingImage"
            @click="imageInput?.click()"
          >
            <svg viewBox="0 0 24 24" fill="none" class="size-5" aria-hidden="true">
              <path d="M4 7.5A1.5 1.5 0 0 1 5.5 6h2l1.2-1.5h6.6L16.5 6h2A1.5 1.5 0 0 1 20 7.5v10a1.5 1.5 0 0 1-1.5 1.5h-13A1.5 1.5 0 0 1 4 17.5v-10Z" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" />
              <circle cx="12" cy="12.5" r="3.5" stroke="currentColor" stroke-width="1.7" />
            </svg>
          </button>
          <textarea
            id="agent-message"
            v-model="input"
            rows="2"
            maxlength="4000"
            class="min-h-11 min-w-0 flex-1 resize-none rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-base text-slate-900 outline-none focus:border-indigo-500 focus:ring-4 focus:ring-indigo-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100 dark:focus:ring-indigo-950 sm:text-sm"
            placeholder="例如：明天安排准备周会"
            :disabled="isSending || isLoadingHistory || isProcessingImage || hasPendingApproval()"
            @paste="handlePaste"
          ></textarea>
          <button
            type="submit"
            class="min-h-11 shrink-0 rounded-xl bg-indigo-600 px-4 text-sm font-semibold text-white transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
            :disabled="isSending || isLoadingHistory || isProcessingImage || hasPendingApproval() || (!input.trim() && !pendingImage)"
          >
            {{ isProcessingImage ? '处理中…' : '发送' }}
          </button>
        </div>
      </form>
    </div>

    <button
      ref="assistantButton"
      type="button"
      class="pointer-events-auto fixed inline-flex min-h-11 touch-none items-center gap-2 rounded-full bg-indigo-600 px-5 text-sm font-semibold text-white shadow-lg shadow-indigo-300/50 transition-colors hover:bg-indigo-700 dark:shadow-indigo-950/50"
      :class="buttonPosition ? 'left-0 top-0 right-auto bottom-auto cursor-move' : 'bottom-4 right-4 cursor-grab active:cursor-grabbing sm:bottom-6 sm:right-6'"
      :style="buttonPosition ? { left: `${buttonPosition.x}px`, top: `${buttonPosition.y}px` } : undefined"
      :aria-expanded="isOpen"
      @pointerdown="startDrag($event, 'button')"
      @pointermove="moveDrag"
      @pointerup="endDrag"
      @pointercancel="endDrag"
      @click="handleFloatingButtonClick"
    >
      <svg viewBox="0 0 24 24" fill="none" class="size-5" aria-hidden="true">
        <path d="M7 9h10M7 13h6m-7 7-3 1 1-4a8 8 0 1 1 3 3Z" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" />
      </svg>
      AI 助手
    </button>
  </section>
</template>

<style scoped>
.agent-markdown :deep(p) {
  margin: 0.35rem 0;
  overflow-wrap: anywhere;
}

.agent-markdown :deep(p:first-child) {
  margin-top: 0;
}

.agent-markdown :deep(p:last-child) {
  margin-bottom: 0;
}

.agent-markdown :deep(strong) {
  font-weight: 600;
}

.agent-markdown :deep(ul),
.agent-markdown :deep(ol) {
  margin: 0.4rem 0;
  padding-left: 1.25rem;
}

.agent-markdown :deep(ul) {
  list-style: disc;
}

.agent-markdown :deep(ol) {
  list-style: decimal;
}

.agent-markdown :deep(pre) {
  overflow-x: auto;
  border-radius: 0.5rem;
  background: rgb(15 23 42 / 0.08);
  padding: 0.6rem 0.75rem;
}

.agent-markdown :deep(code) {
  border-radius: 0.25rem;
  background: rgb(15 23 42 / 0.08);
  padding: 0.1rem 0.25rem;
}

.agent-markdown :deep(pre code) {
  background: transparent;
  padding: 0;
}

.agent-markdown :deep(a) {
  color: #4f46e5;
  text-decoration: underline;
  text-underline-offset: 2px;
}

:global(.dark) .agent-markdown :deep(pre),
:global(.dark) .agent-markdown :deep(code) {
  background: rgb(148 163 184 / 0.14);
}

:global(.dark) .agent-markdown :deep(a) {
  color: #a5b4fc;
}
</style>
