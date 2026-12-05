<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import type { Task, TaskPriority, TaskStatus } from '../types/task'

const props = defineProps<{
  modelValue: boolean
  task?: Task | null
}>()

const emit = defineEmits<{
  'update:modelValue': [value: boolean]
  create: [task: Task]
  update: [task: Task]
}>()

const form = reactive<{
  title: string
  description: string
  status: TaskStatus
  priority: TaskPriority
  dueDate: string
  dueTime: string
}>({
  title: '',
  description: '',
  status: 'todo',
  priority: 'medium',
  dueDate: getTodayLocalDate(),
  dueTime: '',
})

const isEditing = computed(() => Boolean(props.task))
const titleError = ref('')

function getTodayLocalDate(): string {
  const today = new Date()
  const year = today.getFullYear()
  const month = String(today.getMonth() + 1).padStart(2, '0')
  const day = String(today.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

function createTaskId(): string {
  if (typeof globalThis.crypto?.randomUUID === 'function') {
    return globalThis.crypto.randomUUID()
  }
  return `${Date.now()}-${Math.random().toString(36).slice(2)}`
}

watch(
  () => [props.modelValue, props.task] as const,
  ([isOpen, task]) => {
    if (!isOpen) {
      return
    }

    titleError.value = ''
    if (task) {
      form.title = task.title
      form.description = task.description
      form.status = task.status
      form.priority = task.priority
      const dueDateParts = (task.dueDate ?? '').split(' ')
      form.dueDate = dueDateParts[0] ?? ''
      form.dueTime = dueDateParts[1] ?? ''
      return
    }

    form.title = ''
    form.description = ''
    form.status = 'todo'
    form.priority = 'medium'
    form.dueDate = getTodayLocalDate()
    form.dueTime = ''
  },
)

function close() {
  emit('update:modelValue', false)
}

function submit() {
  const title = form.title.trim()
  if (!title) {
    titleError.value = '标题不能为空'
    return
  }

  const task: Task = {
    id: props.task?.id ?? createTaskId(),
    title,
    description: form.description.trim(),
    status: isEditing.value ? form.status : 'todo',
    priority: form.priority,
    dueDate: form.dueDate
      ? `${form.dueDate}${form.dueTime ? ` ${form.dueTime}` : ''}`
      : null,
    createdAt: props.task?.createdAt ?? new Date().toISOString(),
  }
  if (isEditing.value) {
    emit('update', task)
  } else {
    emit('create', task)
  }
  close()
}
</script>

<template>
  <Teleport to="body">
    <div
      v-if="modelValue"
      class="fixed inset-0 z-50 flex items-end justify-center bg-slate-950/40 p-0 sm:items-center sm:p-4"
      @click.self="close"
      @keydown.esc.window="close"
    >
      <section
        role="dialog"
        aria-modal="true"
        aria-labelledby="task-modal-title"
        class="task-modal-sheet max-h-[90dvh] w-full max-w-lg overflow-y-auto rounded-t-2xl rounded-b-none bg-white p-6 pb-[calc(1.5rem+env(safe-area-inset-bottom))] shadow-2xl dark:bg-slate-900 sm:rounded-2xl sm:p-8 sm:pb-8"
      >
        <div class="mb-6 flex items-start justify-between">
          <div>
            <h2 id="task-modal-title" class="text-xl font-semibold text-slate-900 dark:text-slate-100">
              {{ isEditing ? '编辑任务' : '新建任务' }}
            </h2>
            <p class="mt-1 text-sm text-slate-500 dark:text-slate-400">
              {{ isEditing ? '修改任务信息并保存。' : '填写任务信息，稍后可以继续编辑。' }}
            </p>
          </div>
          <button
            type="button"
            class="-mr-2 -mt-2 flex size-11 items-center justify-center rounded-lg text-xl leading-none text-slate-400 transition hover:bg-slate-100 hover:text-slate-700 dark:text-slate-500 dark:hover:bg-slate-800 dark:hover:text-slate-200"
            aria-label="关闭弹窗"
            @click="close"
          >
            ×
          </button>
        </div>

        <form class="space-y-5" @submit.prevent="submit">
          <div>
            <label for="task-title" class="mb-2 block text-sm font-medium text-slate-700 dark:text-slate-300">
              标题 <span class="text-rose-500">*</span>
            </label>
            <input
              id="task-title"
              v-model="form.title"
              type="text"
              autofocus
              aria-required="true"
              :aria-invalid="Boolean(titleError)"
              :aria-describedby="titleError ? 'task-title-error' : undefined"
              class="min-h-11 w-full rounded-lg border border-slate-300 bg-white px-3.5 py-2.5 text-base text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-indigo-500 focus:ring-4 focus:ring-indigo-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100 dark:placeholder:text-slate-500 dark:focus:ring-indigo-950 sm:text-sm"
              placeholder="输入任务标题"
              @input="titleError = ''"
            />
            <p v-if="titleError" id="task-title-error" class="mt-2 text-sm text-rose-600 dark:text-rose-400" role="alert">
              {{ titleError }}
            </p>
          </div>

          <div>
            <label for="task-description" class="mb-2 block text-sm font-medium text-slate-700 dark:text-slate-300">
              描述 <span class="font-normal text-slate-400">（选填）</span>
            </label>
            <textarea
              id="task-description"
              v-model="form.description"
              rows="3"
              class="w-full resize-y rounded-lg border border-slate-300 bg-white px-3.5 py-2.5 text-base text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-indigo-500 focus:ring-4 focus:ring-indigo-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100 dark:placeholder:text-slate-500 dark:focus:ring-indigo-950 sm:text-sm"
              placeholder="补充任务细节"
            ></textarea>
          </div>

          <div>
            <label for="task-priority" class="mb-2 block text-sm font-medium text-slate-700 dark:text-slate-300">
              优先级
            </label>
            <select
              id="task-priority"
              v-model="form.priority"
              class="min-h-11 w-full rounded-lg border border-slate-300 bg-white px-3.5 py-2.5 text-base text-slate-900 outline-none transition focus:border-indigo-500 focus:ring-4 focus:ring-indigo-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100 dark:focus:ring-indigo-950 sm:text-sm"
            >
              <option value="low">低</option>
              <option value="medium">中</option>
              <option value="high">高</option>
            </select>
          </div>

          <div v-if="isEditing">
            <label for="task-status" class="mb-2 block text-sm font-medium text-slate-700 dark:text-slate-300">
              状态
            </label>
            <select
              id="task-status"
              v-model="form.status"
              class="min-h-11 w-full rounded-lg border border-slate-300 bg-white px-3.5 py-2.5 text-base text-slate-900 outline-none transition focus:border-indigo-500 focus:ring-4 focus:ring-indigo-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100 dark:focus:ring-indigo-950 sm:text-sm"
            >
              <option value="todo">待办</option>
              <option value="in-progress">进行中</option>
              <option value="done">已完成</option>
            </select>
          </div>

          <div>
            <label for="task-due-date" class="mb-2 block text-sm font-medium text-slate-700 dark:text-slate-300">
              截止日期 <span class="font-normal text-slate-400">（选填）</span>
            </label>
            <div class="flex gap-2">
              <input
                id="task-due-date"
                v-model="form.dueDate"
                type="date"
                class="min-h-11 min-w-0 flex-1 rounded-lg border border-slate-300 bg-white px-3.5 py-2.5 text-base text-slate-900 outline-none transition focus:border-indigo-500 focus:ring-4 focus:ring-indigo-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100 dark:focus:ring-indigo-950 sm:text-sm"
              />
              <input
                v-model="form.dueTime"
                type="time"
                step="60"
                aria-label="截止时间（可选）"
                :disabled="!form.dueDate"
                class="min-h-11 w-32 rounded-lg border border-slate-300 bg-white px-2 text-base text-slate-900 outline-none transition focus:border-indigo-500 focus:ring-4 focus:ring-indigo-100 disabled:opacity-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100 dark:focus:ring-indigo-950 sm:text-sm"
              />
              <button
                type="button"
                class="min-h-11 shrink-0 rounded-lg px-3 text-sm font-medium text-slate-600 transition hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
                :disabled="!form.dueDate"
                @click="form.dueDate = ''; form.dueTime = ''"
              >
                清除
              </button>
            </div>
          </div>

          <div class="flex justify-end gap-3 border-t border-slate-100 pt-5 dark:border-slate-800">
            <button
              type="button"
              class="min-h-11 rounded-lg px-4 text-sm font-medium text-slate-600 transition hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
              @click="close"
            >
              取消
            </button>
            <button
              type="submit"
              class="min-h-11 rounded-lg bg-indigo-600 px-4 text-sm font-medium text-white shadow-sm transition hover:bg-indigo-700 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600"
            >
              {{ isEditing ? '保存修改' : '创建任务' }}
            </button>
          </div>
        </form>
      </section>
    </div>
  </Teleport>
</template>
