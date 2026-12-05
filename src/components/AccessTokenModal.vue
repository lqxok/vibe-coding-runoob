<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import {
  ACCESS_TOKEN_REQUIRED_EVENT,
  acceptAccessToken,
  API_BASE_URL,
} from '../utils/api'

const isOpen = ref(false)
const token = ref('')
const errorMessage = ref('')
const isVerifying = ref(false)

function showModal() {
  isOpen.value = true
  errorMessage.value = ''
}

onMounted(() => {
  window.addEventListener(ACCESS_TOKEN_REQUIRED_EVENT, showModal)
})

onBeforeUnmount(() => {
  window.removeEventListener(ACCESS_TOKEN_REQUIRED_EVENT, showModal)
})

async function submitToken() {
  const enteredToken = token.value.trim()
  if (!enteredToken) {
    errorMessage.value = '请输入访问口令'
    return
  }

  isVerifying.value = true
  errorMessage.value = ''
  try {
    const response = await fetch(`${API_BASE_URL}/api/auth/verify`, {
      method: 'POST',
      headers: { 'X-Access-Token': enteredToken },
    })
    if (response.status === 401) {
      errorMessage.value = '访问口令错误，请重试'
      return
    }
    if (!response.ok) {
      errorMessage.value = `验证失败（HTTP ${response.status}）`
      return
    }

    const result = (await response.json()) as { valid: boolean }
    if (!result.valid) {
      errorMessage.value = '访问口令错误，请重试'
      return
    }

    token.value = ''
    isOpen.value = false
    acceptAccessToken(enteredToken)
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '口令验证失败'
  } finally {
    isVerifying.value = false
  }
}
</script>

<template>
  <Teleport to="body">
    <div
      v-if="isOpen"
      class="fixed inset-0 z-[100] flex items-center justify-center bg-slate-950/50 p-4"
    >
      <form
        role="dialog"
        aria-modal="true"
        aria-labelledby="access-token-title"
        class="w-full max-w-sm rounded-2xl bg-white p-6 shadow-2xl dark:bg-slate-900"
        @submit.prevent="submitToken"
      >
        <h2 id="access-token-title" class="text-lg font-semibold text-slate-900 dark:text-slate-100">
          请输入访问口令
        </h2>
        <label for="app-access-token" class="sr-only">访问口令</label>
        <input
          id="app-access-token"
          v-model="token"
          type="password"
          autocomplete="current-password"
          autofocus
          class="mt-4 min-h-11 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-base text-slate-900 outline-none focus:border-indigo-500 focus:ring-4 focus:ring-indigo-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100 dark:focus:ring-indigo-950"
          placeholder="访问口令"
          :disabled="isVerifying"
        />
        <p v-if="errorMessage" class="mt-2 text-sm text-rose-600 dark:text-rose-400" role="alert">
          {{ errorMessage }}
        </p>
        <button
          type="submit"
          class="mt-4 min-h-11 w-full rounded-lg bg-indigo-600 px-4 text-sm font-semibold text-white transition hover:bg-indigo-700 disabled:opacity-60"
          :disabled="isVerifying"
        >
          {{ isVerifying ? '正在验证…' : '确认' }}
        </button>
      </form>
    </div>
  </Teleport>
</template>
