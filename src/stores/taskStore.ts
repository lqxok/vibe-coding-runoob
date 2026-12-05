import { reactive, ref } from 'vue'
import type { Task } from '../types/task'
import { API_BASE_URL, apiFetch } from '../utils/api'

export const tasks = reactive<Task[]>([])
export const isLoading = ref(false)
export const errorMessage = ref('')

export function replaceTasks(updatedTasks: Task[]): void {
  tasks.splice(0, tasks.length, ...updatedTasks)
  errorMessage.value = ''
}

function getErrorMessage(error: unknown): string {
  return error instanceof Error ? error.message : '未知错误'
}

async function request(path = '', options: RequestInit = {}): Promise<Response> {
  const headers = new Headers(options.headers)
  if (options.body !== undefined) {
    headers.set('Content-Type', 'application/json')
  }

  const response = await apiFetch(`${API_BASE_URL}/api/tasks${path}`, {
    ...options,
    headers,
  })

  if (!response.ok) {
    throw new Error(`HTTP ${response.status} ${response.statusText}`.trim())
  }
  return response
}

export async function loadTasks(): Promise<void> {
  isLoading.value = true
  errorMessage.value = ''

  try {
    const response = await request()
    const loadedTasks = (await response.json()) as Task[]
    tasks.splice(0, tasks.length, ...loadedTasks)
  } catch (error) {
    errorMessage.value = `加载任务失败：${getErrorMessage(error)}`
  } finally {
    isLoading.value = false
  }
}

export async function addTask(task: Task): Promise<void> {
  errorMessage.value = ''

  try {
    const response = await request('', {
      method: 'POST',
      body: JSON.stringify(task),
    })
    tasks.push((await response.json()) as Task)
  } catch (error) {
    errorMessage.value = `创建任务失败：${getErrorMessage(error)}`
  }
}

export async function updateTask(updatedTask: Task): Promise<void> {
  errorMessage.value = ''

  try {
    const response = await request(`/${encodeURIComponent(updatedTask.id)}`, {
      method: 'PUT',
      body: JSON.stringify(updatedTask),
    })
    const savedTask = (await response.json()) as Task
    const existingTask = tasks.find((task) => task.id === savedTask.id)
    if (existingTask) {
      Object.assign(existingTask, savedTask)
    }
  } catch (error) {
    errorMessage.value = `更新任务失败：${getErrorMessage(error)}`
  }
}

export async function deleteTask(id: string): Promise<void> {
  errorMessage.value = ''

  try {
    await request(`/${encodeURIComponent(id)}`, { method: 'DELETE' })
    const taskIndex = tasks.findIndex((task) => task.id === id)
    if (taskIndex !== -1) {
      tasks.splice(taskIndex, 1)
    }
  } catch (error) {
    errorMessage.value = `删除任务失败：${getErrorMessage(error)}`
  }
}
