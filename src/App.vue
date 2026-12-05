<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import AccessTokenModal from './components/AccessTokenModal.vue'
import AgentAssistant from './components/AgentAssistant.vue'
import KanbanBoard from './components/KanbanBoard.vue'
import TaskList from './components/TaskList.vue'
import TaskModal from './components/TaskModal.vue'
import ThemeToggle from './components/ThemeToggle.vue'
import {
  addTask,
  deleteTask,
  errorMessage,
  isLoading,
  loadTasks,
  replaceTasks,
  tasks,
  updateTask,
} from './stores/taskStore'
import type { Task, TaskStatus } from './types/task'

const isTaskModalOpen = ref(false)
const editingTask = ref<Task | null>(null)
const activeView = ref<'list' | 'kanban'>('list')
const isMobileMenuOpen = ref(false)
const completedCount = computed(() => tasks.filter((task) => task.status === 'done').length)

onMounted(() => {
  void loadTasks()
})

function toggleTask(id: string) {
  const task = tasks.find((item) => item.id === id)
  if (task) {
    updateTask({ ...task, status: task.status === 'done' ? 'todo' : 'done' })
  }
}

function changeTaskStatus(id: string, status: TaskStatus) {
  const task = tasks.find((item) => item.id === id)
  if (task) {
    updateTask({ ...task, status })
  }
}

function openCreateTask() {
  editingTask.value = null
  isTaskModalOpen.value = true
}

function openEditTask(id: string) {
  const task = tasks.find((item) => item.id === id)
  if (task) {
    editingTask.value = task
    isTaskModalOpen.value = true
  }
}

</script>

<template>
  <div class="box-border min-h-screen w-full max-w-[100vw] overflow-x-hidden bg-slate-50 text-slate-900 dark:bg-slate-950 dark:text-slate-100">
    <header class="border-b border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
      <nav class="mx-auto flex w-full max-w-6xl items-center justify-between gap-2 px-4 py-3 sm:px-8 sm:py-4">
        <a href="#" class="flex min-w-0 items-center gap-2 sm:gap-3" aria-label="Vibe Coding Runoob 首页">
          <span class="flex size-10 shrink-0 items-center justify-center rounded-xl bg-indigo-600 text-white shadow-sm shadow-indigo-200">
            <svg viewBox="0 0 24 24" fill="none" class="size-5" aria-hidden="true">
              <path d="m5 12 4 4L19 6" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
          </span>
          <span class="truncate text-base font-semibold tracking-tight text-slate-900 dark:text-slate-100 sm:text-lg">Vibe Coding Runoob</span>
        </a>
        <div class="relative flex shrink-0 items-center gap-1 sm:gap-3">
          <div class="hidden items-center gap-2 text-sm text-slate-500 dark:text-slate-400 sm:flex">
            <span class="size-2 rounded-full bg-emerald-500"></span>
            今天也要保持专注
          </div>
          <ThemeToggle />
          <button
            type="button"
            class="flex size-11 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600 transition hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700 sm:hidden"
            :aria-expanded="isMobileMenuOpen"
            aria-controls="mobile-navigation"
            :aria-label="isMobileMenuOpen ? '关闭导航菜单' : '打开导航菜单'"
            @click="isMobileMenuOpen = !isMobileMenuOpen"
          >
            <svg v-if="!isMobileMenuOpen" viewBox="0 0 24 24" fill="none" class="size-5" aria-hidden="true">
              <path d="M4 6h16M4 12h16M4 18h16" stroke="currentColor" stroke-width="2" stroke-linecap="round" />
            </svg>
            <svg v-else viewBox="0 0 24 24" fill="none" class="size-5" aria-hidden="true">
              <path d="m6 6 12 12M18 6 6 18" stroke="currentColor" stroke-width="2" stroke-linecap="round" />
            </svg>
          </button>
          <div
            v-if="isMobileMenuOpen"
            id="mobile-navigation"
            class="absolute right-0 top-full z-40 mt-2 w-48 rounded-xl border border-slate-200 bg-white p-2 shadow-lg dark:border-slate-700 dark:bg-slate-900 sm:hidden"
          >
            <p class="px-3 py-2 text-xs font-medium text-slate-500 dark:text-slate-400">任务视图</p>
            <button
              type="button"
              class="min-h-11 w-full rounded-lg px-3 text-left text-sm font-medium text-slate-700 hover:bg-slate-100 dark:text-slate-200 dark:hover:bg-slate-800"
              @click="activeView = 'list'; isMobileMenuOpen = false"
            >
              列表
            </button>
            <button
              type="button"
              class="min-h-11 w-full rounded-lg px-3 text-left text-sm font-medium text-slate-700 hover:bg-slate-100 dark:text-slate-200 dark:hover:bg-slate-800"
              @click="activeView = 'kanban'; isMobileMenuOpen = false"
            >
              看板
            </button>
          </div>
        </div>
      </nav>
    </header>

    <main class="mx-auto w-full max-w-6xl px-4 py-10 sm:px-8 sm:py-14">
      <section class="mb-9 flex w-full flex-col gap-5 sm:flex-row sm:items-end sm:justify-between">
        <div class="w-full min-w-0">
          <p class="mb-2 text-sm font-medium text-indigo-600 dark:text-indigo-400">你的工作空间</p>
          <h1 class="text-3xl font-bold tracking-tight text-slate-900 dark:text-slate-100 sm:text-4xl">任务列表</h1>
          <p class="mt-3 max-w-xl text-sm leading-6 text-slate-500 dark:text-slate-400 sm:text-base">
            把想法变成行动，一次专注完成一件事。
          </p>
        </div>
        <div class="flex w-full flex-col-reverse gap-3 sm:w-auto sm:flex-row sm:items-center">
          <div class="flex w-full min-w-0 items-center gap-3 rounded-xl border border-slate-200 bg-white px-4 py-3 shadow-sm dark:border-slate-700 dark:bg-slate-900 sm:w-auto">
            <span class="flex size-10 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600 dark:bg-indigo-950 dark:text-indigo-300">
              <svg viewBox="0 0 24 24" fill="none" class="size-5" aria-hidden="true">
                <path d="M8 5h11M8 12h11M8 19h11M4 5h.01M4 12h.01M4 19h.01" stroke="currentColor" stroke-width="2" stroke-linecap="round" />
              </svg>
            </span>
            <div>
              <p class="text-xs font-medium text-slate-500 dark:text-slate-400">已完成任务</p>
              <p class="text-lg font-semibold text-slate-900 dark:text-slate-100">{{ completedCount }} <span class="text-sm font-normal text-slate-400 dark:text-slate-500">/ {{ tasks.length }}</span></p>
            </div>
          </div>
          <button
            type="button"
            class="inline-flex min-h-11 w-full items-center justify-center gap-2 rounded-lg bg-indigo-600 px-4 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600 disabled:cursor-not-allowed disabled:opacity-60 sm:w-auto"
            :disabled="isLoading"
            @click="openCreateTask"
          >
            <span aria-hidden="true">+</span>
            新建任务
          </button>
        </div>
      </section>

      <div class="mb-5 flex gap-2 border-b border-slate-200" role="tablist" aria-label="任务视图">
        <button
          type="button"
          role="tab"
          :aria-selected="activeView === 'list'"
          class="min-h-11 border-b-2 px-4 text-sm font-medium transition"
          :class="activeView === 'list' ? 'border-indigo-600 text-indigo-700 dark:text-indigo-300' : 'border-transparent text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-200'"
          @click="activeView = 'list'"
        >
          列表
        </button>
        <button
          type="button"
          role="tab"
          :aria-selected="activeView === 'kanban'"
          class="min-h-11 border-b-2 px-4 text-sm font-medium transition"
          :class="activeView === 'kanban' ? 'border-indigo-600 text-indigo-700 dark:text-indigo-300' : 'border-transparent text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-200'"
          @click="activeView = 'kanban'"
        >
          看板
        </button>
      </div>

      <p v-if="isLoading" class="mb-4 text-sm text-slate-500 dark:text-slate-400" role="status">
        正在从服务器加载任务…
      </p>
      <div
        v-if="errorMessage"
        class="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700 dark:border-rose-900 dark:bg-rose-950/40 dark:text-rose-300"
        role="alert"
      >
        <span>{{ errorMessage }}</span>
        <button
          type="button"
          class="min-h-11 rounded-lg px-3 font-medium underline underline-offset-2"
          @click="loadTasks"
        >
          重试
        </button>
      </div>

      <template v-if="!isLoading">
        <TaskList
          v-if="activeView === 'list'"
          :tasks="tasks"
          @toggle="toggleTask"
          @delete="deleteTask"
          @edit="openEditTask"
        />
        <KanbanBoard
          v-else
          :tasks="tasks"
          @toggle="toggleTask"
          @delete="deleteTask"
          @edit="openEditTask"
          @status-change="changeTaskStatus"
        />
      </template>
    </main>
    <TaskModal
      v-model="isTaskModalOpen"
      :task="editingTask"
      @create="addTask"
      @update="updateTask"
    />
    <AgentAssistant @tasks-updated="replaceTasks" />
    <AccessTokenModal />
  </div>
</template>
