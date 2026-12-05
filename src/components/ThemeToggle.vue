<script setup lang="ts">
import { ref } from 'vue'

type Theme = 'light' | 'dark'

const storageKey = 'vibe-coding-runoob-theme'
const storedTheme = localStorage.getItem(storageKey)
const theme = ref<Theme>(
  storedTheme === 'light' || storedTheme === 'dark'
    ? storedTheme
    : window.matchMedia('(prefers-color-scheme: dark)').matches
      ? 'dark'
      : 'light',
)

function applyTheme(value: Theme) {
  document.documentElement.classList.toggle('dark', value === 'dark')
}

applyTheme(theme.value)

function toggleTheme() {
  theme.value = theme.value === 'dark' ? 'light' : 'dark'
  applyTheme(theme.value)
  localStorage.setItem(storageKey, theme.value)
}
</script>

<template>
  <button
    type="button"
    class="flex size-11 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600 transition hover:bg-slate-100 hover:text-slate-900 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700 dark:hover:text-white"
    :aria-label="theme === 'dark' ? '切换到亮色模式' : '切换到深色模式'"
    :title="theme === 'dark' ? '切换到亮色模式' : '切换到深色模式'"
    @click="toggleTheme"
  >
    <svg
      v-if="theme === 'dark'"
      viewBox="0 0 24 24"
      fill="none"
      class="size-5"
      aria-hidden="true"
    >
      <circle cx="12" cy="12" r="4" stroke="currentColor" stroke-width="1.8" />
      <path d="M12 2v2m0 16v2M4.93 4.93l1.42 1.42m11.3 11.3 1.42 1.42M2 12h2m16 0h2M4.93 19.07l1.42-1.42m11.3-11.3 1.42-1.42" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" />
    </svg>
    <svg
      v-else
      viewBox="0 0 24 24"
      fill="none"
      class="size-5"
      aria-hidden="true"
    >
      <path d="M20.2 15.6A8.5 8.5 0 0 1 8.4 3.8 8.5 8.5 0 1 0 20.2 15.6Z" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" />
    </svg>
  </button>
</template>
