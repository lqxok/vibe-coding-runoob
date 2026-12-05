<script setup lang="ts">
import type { Task } from '../types/task'

defineProps<{
  task: Task
}>()

const emit = defineEmits<{
  toggle: []
  delete: []
}>()

const priorityLabels = {
  low: '低优先级',
  medium: '中优先级',
  high: '高优先级',
}

const priorityBorderClasses = {
  low: 'border-l-emerald-500 dark:border-l-emerald-400',
  medium: 'border-l-amber-400 dark:border-l-amber-300',
  high: 'border-l-rose-500 dark:border-l-rose-400',
}

const priorityBadgeClasses = {
  low: 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300',
  medium: 'bg-amber-50 text-amber-700 dark:bg-amber-950 dark:text-amber-300',
  high: 'bg-rose-50 text-rose-700 dark:bg-rose-950 dark:text-rose-300',
}

function formatDate(date: string) {
  const dateParts = /^(\d{4})-(\d{2})-(\d{2})$/.exec(date)
  if (!dateParts) {
    return '日期无效'
  }

  const year = Number(dateParts[1])
  const month = Number(dateParts[2])
  const day = Number(dateParts[3])
  const parsedDate = new Date(`${date}T00:00:00`)
  if (
    Number.isNaN(parsedDate.getTime()) ||
    parsedDate.getFullYear() !== year ||
    parsedDate.getMonth() !== month - 1 ||
    parsedDate.getDate() !== day
  ) {
    return '日期无效'
  }

  return new Intl.DateTimeFormat('zh-CN', {
    month: 'short',
    day: 'numeric',
  }).format(parsedDate)
}
</script>

<template>
  <article
    class="flex items-start gap-4 rounded-2xl border border-slate-200 border-l-4 bg-white p-5 shadow-sm transition duration-200 hover:scale-[1.02] hover:border-indigo-200 hover:shadow-md dark:border-slate-700 dark:bg-slate-800 dark:hover:border-indigo-500 sm:p-6"
    :class="priorityBorderClasses[task.priority]"
  >
    <label class="flex size-11 shrink-0 cursor-pointer items-center justify-center" :aria-label="`切换${task.title}完成状态`">
      <input
        type="checkbox"
        :checked="task.status === 'done'"
        :aria-label="task.status === 'done' ? `标记${task.title}为未完成` : `标记${task.title}为已完成`"
        class="size-5 cursor-pointer rounded border-slate-300 accent-indigo-600"
        @change="emit('toggle')"
      />
    </label>

    <div class="min-w-0 flex-1">
      <h3
        class="font-semibold text-slate-900 dark:text-slate-100"
        :class="{ 'text-slate-400 line-through dark:text-slate-500': task.status === 'done' }"
      >
        {{ task.title }}
      </h3>
      <p class="mt-2 text-sm leading-6 text-slate-500 dark:text-slate-400">{{ task.description }}</p>
      <div class="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2 text-xs">
        <span class="rounded-full px-2.5 py-1 font-medium" :class="priorityBadgeClasses[task.priority]">
          {{ priorityLabels[task.priority] }}
        </span>
        <span class="flex items-center gap-1.5 text-slate-500 dark:text-slate-400">
          <svg viewBox="0 0 16 16" fill="none" class="size-4" aria-hidden="true">
            <rect x="2.25" y="3.5" width="11.5" height="10" rx="1.5" stroke="currentColor" stroke-width="1.3" />
            <path d="M5 2.5v2M11 2.5v2M2.5 6.5h11" stroke="currentColor" stroke-width="1.3" stroke-linecap="round" />
          </svg>
          截止 {{ formatDate(task.dueDate) }}
        </span>
      </div>
    </div>

    <button
      type="button"
      :aria-label="`删除${task.title}`"
      class="-mr-2 -mt-2 flex size-11 shrink-0 items-center justify-center rounded-lg text-xl leading-none text-slate-400 transition hover:bg-rose-50 hover:text-rose-600 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600 dark:text-slate-500 dark:hover:bg-rose-950 dark:hover:text-rose-300"
      @click="emit('delete')"
    >
      ×
    </button>
  </article>
</template>
