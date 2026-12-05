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
}>()

const filters: { label: string; status: TaskStatus | 'all' }[] = [
  { label: '全部', status: 'all' },
  { label: '待办', status: 'todo' },
  { label: '进行中', status: 'in-progress' },
  { label: '完成', status: 'done' },
]

const activeFilter = ref<TaskStatus | 'all'>('all')

const visibleTasks = computed(() =>
  [...props.tasks]
    .sort((a, b) => new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime())
    .filter((task) => activeFilter.value === 'all' || task.status === activeFilter.value),
)
</script>

<template>
  <section aria-label="任务列表">
    <div class="mb-4 flex flex-wrap items-center justify-between gap-3">
      <div class="flex flex-wrap gap-2" role="group" aria-label="按任务状态筛选">
        <button
          v-for="filter in filters"
          :key="filter.status"
          type="button"
          class="min-h-11 rounded-lg px-3.5 text-sm font-medium transition"
          :class="
            activeFilter === filter.status
              ? 'bg-indigo-600 text-white shadow-sm shadow-indigo-200'
              : 'bg-white text-slate-600 ring-1 ring-inset ring-slate-200 hover:bg-slate-100 dark:bg-slate-800 dark:text-slate-300 dark:ring-slate-700 dark:hover:bg-slate-700'
          "
          :aria-pressed="activeFilter === filter.status"
          @click="activeFilter = filter.status"
        >
          {{ filter.label }}
        </button>
      </div>
      <span class="text-sm text-slate-500 dark:text-slate-400">{{ visibleTasks.length }} 项</span>
    </div>

    <ul v-if="visibleTasks.length > 0" class="space-y-3">
      <li v-for="task in visibleTasks" :key="task.id">
        <TaskCard
          :task="task"
          @toggle="emit('toggle', task.id)"
          @delete="emit('delete', task.id)"
          @edit="emit('edit', task.id)"
        />
      </li>
    </ul>

    <div
      v-else
      class="rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-12 text-center dark:border-slate-700 dark:bg-slate-900"
      role="status"
    >
      <p v-if="tasks.length === 0" class="text-sm text-slate-500 dark:text-slate-400">
        还没有任务，点击右上角“+ 新建任务”创建第一个吧
      </p>
      <p v-else class="text-sm text-slate-500 dark:text-slate-400">该状态下暂无任务</p>
    </div>
  </section>
</template>
