<script setup lang="ts">
import { computed, ref } from 'vue'
import TaskCard from './TaskCard.vue'
import type { Task, TaskStatus } from '../types/task'

const props = defineProps<{
  tasks: Task[]
}>()

const emit = defineEmits<{
  toggle: [id: string]
  delete: [id: string]
  edit: [id: string]
  'status-change': [id: string, status: TaskStatus]
}>()

const columns: {
  label: string
  status: TaskStatus
  dotClass: string
}[] = [
  { label: '待办', status: 'todo', dotClass: 'bg-slate-400' },
  { label: '进行中', status: 'in-progress', dotClass: 'bg-indigo-500' },
  { label: '已完成', status: 'done', dotClass: 'bg-emerald-500' },
]

const groupedTasks = computed<Record<TaskStatus, Task[]>>(() => ({
  todo: props.tasks.filter((task) => task.status === 'todo'),
  'in-progress': props.tasks.filter((task) => task.status === 'in-progress'),
  done: props.tasks.filter((task) => task.status === 'done'),
}))

const draggedTaskId = ref<string | null>(null)
const dragOverColumn = ref<TaskStatus | null>(null)

function startDrag(event: DragEvent, taskId: string) {
  draggedTaskId.value = taskId
  if (event.dataTransfer) {
    event.dataTransfer.effectAllowed = 'move'
    event.dataTransfer.setData('text/plain', taskId)
  }
}

function dropTask(event: DragEvent, status: TaskStatus) {
  const taskId = event.dataTransfer?.getData('text/plain') || draggedTaskId.value
  const task = props.tasks.find((item) => item.id === taskId)

  if (task && task.status !== status) {
    emit('status-change', task.id, status)
  }

  draggedTaskId.value = null
  dragOverColumn.value = null
}
</script>

<template>
  <div class="grid grid-cols-1 gap-4 lg:grid-cols-3">
    <section
      v-for="column in columns"
      :key="column.status"
      class="rounded-2xl border p-4 transition-colors sm:p-5"
      :class="
        dragOverColumn === column.status
          ? 'border-indigo-300 bg-indigo-50/70 dark:border-indigo-700 dark:bg-indigo-950/40'
          : 'border-slate-200 bg-slate-100/70 dark:border-slate-800 dark:bg-slate-900/70'
      "
      :aria-label="`${column.label}任务`"
      @dragover.prevent
      @dragenter="dragOverColumn = column.status"
      @dragleave.self="dragOverColumn = null"
      @drop.prevent="dropTask($event, column.status)"
    >
      <header class="mb-4 flex items-center justify-between">
        <h2 class="flex items-center gap-2 text-sm font-semibold text-slate-800 dark:text-slate-200">
          <span class="size-2.5 rounded-full" :class="column.dotClass"></span>
          {{ column.label }}
        </h2>
        <span class="rounded-full bg-white px-2.5 py-1 text-xs font-medium text-slate-500 dark:bg-slate-800 dark:text-slate-400">
          {{ groupedTasks[column.status].length }}
        </span>
      </header>

      <div class="min-h-36 space-y-3">
        <div
          v-for="task in groupedTasks[column.status]"
          :key="task.id"
          draggable="true"
          class="cursor-grab transition active:cursor-grabbing"
          :class="{ 'opacity-50': draggedTaskId === task.id }"
          @dragstart="startDrag($event, task.id)"
          @dragend="draggedTaskId = null"
        >
          <TaskCard
            :task="task"
            @toggle="emit('toggle', task.id)"
            @delete="emit('delete', task.id)"
            @edit="emit('edit', task.id)"
          />
        </div>

        <p
          v-if="groupedTasks[column.status].length === 0"
          class="rounded-xl border border-dashed border-slate-300 px-3 py-6 text-center text-xs text-slate-400 dark:border-slate-700 dark:text-slate-500"
        >
          拖拽任务到此处
        </p>
      </div>
    </section>
  </div>
</template>
