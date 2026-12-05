import { reactive, watch } from 'vue'
import type { Task } from '../types/task'
import { hasStoredTasks, loadTasks, saveTasks } from '../utils/storage'

function createExampleTasks(): Task[] {
  return [
    {
      id: 'example-task-1',
      title: '整理本周任务',
      description: '梳理本周的重点事项并安排优先级。',
      status: 'done',
      priority: 'medium',
      dueDate: '2026-12-06',
      createdAt: '2026-12-04T09:00:00',
    },
    {
      id: 'example-task-2',
      title: '完成任务管理页面',
      description: '搭建任务列表和新建任务弹窗，完善基础交互。',
      status: 'in-progress',
      priority: 'high',
      dueDate: '2026-12-08',
      createdAt: '2026-12-05T09:00:00',
    },
    {
      id: 'example-task-3',
      title: '检查任务优先级',
      description: '确认每项任务的优先级和截止时间。',
      status: 'todo',
      priority: 'low',
      dueDate: '2026-12-10',
      createdAt: '2026-12-05T10:00:00',
    },
  ]
}

export const tasks = reactive<Task[]>(
  hasStoredTasks() ? loadTasks() : createExampleTasks(),
)

watch(
  tasks,
  () => saveTasks(tasks),
  { deep: true, immediate: true },
)

export function addTask(task: Task): void {
  tasks.push(task)
}

export function updateTask(updatedTask: Task): void {
  const existingTask = tasks.find((task) => task.id === updatedTask.id)
  if (existingTask) {
    Object.assign(existingTask, updatedTask)
  }
}

export function deleteTask(id: string): void {
  const taskIndex = tasks.findIndex((task) => task.id === id)
  if (taskIndex !== -1) {
    tasks.splice(taskIndex, 1)
  }
}
