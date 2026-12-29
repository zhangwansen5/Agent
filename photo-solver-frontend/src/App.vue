<template>
  <router-view />
</template>

<script setup>
import { onBeforeUnmount, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/stores/auth'
import { useChatStore } from '@/stores/chat'

const router = useRouter()
const authStore = useAuthStore()
const chatStore = useChatStore()

let lastTipAt = 0

/** 任意接口返回 401 时（见 api/http.js 的 notifyUnauthorized），统一退出并跳转登录页 */
function handleAuthExpired() {
  if (!authStore.token) return
  authStore.logout()
  chatStore.newChat()

  const now = Date.now()
  if (now - lastTipAt > 1500) {
    lastTipAt = now
    ElMessage.warning('登录已过期，请重新登录')
  }

  const current = router.currentRoute.value
  if (current.name !== 'login') {
    const fullPath = current.fullPath
    router.replace({
      name: 'login',
      query: fullPath && fullPath !== '/chat' ? { redirect: fullPath } : {},
    })
  }
}

onMounted(() => {
  window.addEventListener('auth:expired', handleAuthExpired)
})

onBeforeUnmount(() => {
  window.removeEventListener('auth:expired', handleAuthExpired)
})
</script>
