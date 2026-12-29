<template>
  <div class="app-layout">
    <!-- 移动端遮罩 -->
    <div v-if="mobileOpen" class="sidebar-mask" @click="closeMobile"></div>

    <!-- 左侧栏 -->
    <aside class="sidebar" :class="{ 'is-open': mobileOpen }">
      <div class="sidebar-brand">
        <BrandMark :size="38" />
        <div class="brand-text">
          <div class="brand-name">拍照识题 Agent</div>
          <div class="brand-sub">AI 智能解题助手</div>
        </div>
      </div>

      <!-- 新建对话 -->
      <button type="button" class="new-chat-btn" :disabled="chatStore.sending" @click="handleNewChat">
        <el-icon :size="17"><Plus /></el-icon>
        <span>新建对话</span>
      </button>

      <!-- 导航 -->
      <nav class="sidebar-nav">
        <router-link to="/chat" class="nav-item" :class="{ active: isChatActive }" @click="closeMobile">
          <el-icon><ChatDotRound /></el-icon>
          <span>拍照识题</span>
        </router-link>
      </nav>

      <!-- 当前对话 -->
      <div class="section-title">
        <span>当前对话</span>
        <button
          v-if="chatStore.messages.length && !chatStore.streaming"
          type="button"
          title="重新加载历史消息"
          @click="chatStore.loadHistory()"
        >
          <el-icon><Refresh /></el-icon>
        </button>
      </div>
      <div class="session-list">
        <div v-if="chatStore.messagesLoading" class="session-placeholder">
          <el-skeleton animated :rows="3" />
        </div>
        <div v-else-if="!chatStore.messages.length" class="session-empty">
          <el-icon :size="20"><ChatLineSquare /></el-icon>
          <span>{{ chatStore.sending || chatStore.streaming ? '正在对话…' : '新对话，发送第一条消息开始' }}</span>
        </div>
        <div v-else class="thread-card">
          <el-icon class="thread-icon"><ChatLineRound /></el-icon>
          <div class="thread-info">
            <div class="thread-title">{{ threadTitle }}</div>
            <div class="thread-meta">{{ chatStore.messages.length }} 条消息 · ID {{ shortThreadId }}</div>
          </div>
        </div>
        <div v-if="chatStore.messages.length" class="thread-actions">
          <button type="button" class="thread-action" @click="handleExportChat">
            <el-icon><Download /></el-icon>
            <span>导出对话</span>
          </button>
        </div>
      </div>

      <!-- 底部用户信息 -->
      <div class="sidebar-footer">
        <div class="user-card">
          <div class="user-avatar">{{ authStore.initial }}</div>
          <div class="user-text">
            <div class="user-name">{{ authStore.displayName }}</div>
            <div class="user-role">已登录</div>
          </div>
          <el-tooltip content="退出登录" placement="top">
            <button type="button" class="logout-btn" @click="handleLogout">
              <el-icon><SwitchButton /></el-icon>
            </button>
          </el-tooltip>
        </div>
      </div>
    </aside>

    <!-- 右侧主区域 -->
    <div class="main-area">
      <header class="topbar">
        <button type="button" class="menu-btn" aria-label="打开菜单" @click="mobileOpen = true">
          <el-icon :size="20"><Expand /></el-icon>
        </button>
        <div class="topbar-title">
          <span class="page-title">{{ currentTitle }}</span>
          <span v-if="route.name === 'chat' && chatStore.streaming" class="streaming-tag">
            <span class="pulse-dot"></span>解析中
          </span>
        </div>
      </header>

      <main class="main-content">
        <router-view />
      </main>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import BrandMark from '@/components/BrandMark.vue'
import { useAuthStore } from '@/stores/auth'
import { useChatStore } from '@/stores/chat'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const chatStore = useChatStore()

const mobileOpen = ref(false)

const isChatActive = computed(() => route.name === 'chat')

const currentTitle = computed(() => '拍照识题')

/** 当前对话标题：取第一条用户消息的摘要 */
const threadTitle = computed(() => {
  const firstUser = chatStore.messages.find((m) => m.role === 'user')
  const text = firstUser?.content?.trim()
  if (!text) return '新对话'
  return text.length > 18 ? `${text.slice(0, 18)}…` : text
})

/** thread_id 缩短展示（完整 UUID 太长） */
const shortThreadId = computed(() => {
  const id = chatStore.threadId || ''
  return id.length > 8 ? `${id.slice(0, 8)}…` : id
})

function closeMobile() {
  mobileOpen.value = false
}

async function handleNewChat() {
  closeMobile()
  await chatStore.newChat()
  ElMessage.success('已开始新对话')
}

/** 把当前对话导出为 Markdown 文件 */
function handleExportChat() {
  const lines = chatStore.messages.map((m) => {
    const who = m.role === 'user' ? '👨‍🏫 我' : '🤖 助手'
    if (m.image_url) return `### ${who}\n\n（题目图片：${m.image_url}）\n\n${m.content || ''}\n`
    return `### ${who}\n\n${m.content || ''}\n`
  })
  const blob = new Blob([`# 拍照识题对话记录\n\n${lines.join('\n---\n\n')}\n`], {
    type: 'text/markdown;charset=utf-8',
  })
  const url = URL.createObjectURL(new Blob([blob]))
  const a = document.createElement('a')
  a.href = url
  a.download = `photo-solver-${new Date().toISOString().slice(0, 10)}.md`
  a.click()
  URL.revokeObjectURL(url)
  ElMessage.success('对话已导出')
}

function handleLogout() {
  chatStore.newChat()
  authStore.logout()
  router.replace({ name: 'login' })
  ElMessage.success('已退出登录')
}

onMounted(() => {
  // 登录后进入布局：加载当前 thread_id 的历史消息
  chatStore.loadHistory()
})
</script>

<style scoped>
.app-layout {
  display: flex;
  height: 100%;
  overflow: hidden;
  background: var(--bg-page);
}

/* ---------- 侧边栏 ---------- */
.sidebar {
  width: 280px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  background: #fff;
  border-right: 1px solid #e8ecf5;
  z-index: 30;
}

.sidebar-brand {
  display: flex;
  align-items: center;
  gap: 11px;
  padding: 20px 18px 14px;
}

.brand-name {
  font-size: 16.5px;
  font-weight: 800;
  color: #111827;
  letter-spacing: 0.2px;
  white-space: nowrap;
}

.brand-sub {
  margin-top: 2px;
  font-size: 12px;
  color: var(--text-muted);
}

.new-chat-btn {
  margin: 4px 16px 12px;
  height: 42px;
  border-radius: 12px;
  border: none;
  background: var(--brand-gradient);
  color: #fff;
  font-size: 14.5px;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 7px;
  cursor: pointer;
  box-shadow: 0 8px 18px rgba(79, 110, 247, 0.28);
  transition: all 0.15s ease;
}

.new-chat-btn:hover {
  filter: brightness(1.05);
  transform: translateY(-1px);
}

.sidebar-nav {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 0 12px 12px;
  border-bottom: 1px solid #eef1f7;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 10px;
  height: 40px;
  padding: 0 12px;
  border-radius: 10px;
  color: #4b5563;
  font-size: 14px;
  font-weight: 500;
  transition: all 0.15s ease;
}

.nav-item .el-icon {
  font-size: 17px;
}

.nav-item:hover {
  background: #f4f6fd;
  color: var(--brand-primary);
}

.nav-item.active {
  background: var(--brand-gradient-soft);
  color: var(--brand-primary);
  font-weight: 600;
}

.section-title {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 20px 8px;
  font-size: 12.5px;
  font-weight: 600;
  color: var(--text-muted);
  letter-spacing: 0.4px;
}

.section-title button {
  border: none;
  background: transparent;
  color: var(--text-muted);
  cursor: pointer;
  display: inline-flex;
  padding: 2px;
  border-radius: 4px;
}

.section-title button:hover {
  color: var(--brand-primary);
  background: #f1f4fd;
}

.session-list {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 0 10px 10px;
}

.session-placeholder {
  padding: 6px 8px;
}

.session-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 28px 0;
  color: var(--text-muted);
  font-size: 13px;
}

.thread-card {
  display: flex;
  align-items: flex-start;
  gap: 9px;
  padding: 10px 12px;
  border-radius: 10px;
  background: var(--brand-gradient-soft);
}

.thread-icon {
  color: var(--brand-primary);
  flex-shrink: 0;
  font-size: 15px;
  margin-top: 2px;
}

.thread-info {
  display: flex;
  flex-direction: column;
  min-width: 0;
  flex: 1;
}

.thread-title {
  font-size: 13.5px;
  color: var(--brand-primary);
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.thread-meta {
  margin-top: 2px;
  font-size: 11.5px;
  color: var(--text-muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.thread-actions {
  margin-top: 8px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.thread-action {
  display: flex;
  align-items: center;
  gap: 8px;
  height: 34px;
  padding: 0 12px;
  border: none;
  border-radius: 9px;
  background: transparent;
  color: #4b5563;
  font-size: 13px;
  cursor: pointer;
  transition: all 0.15s ease;
}

.thread-action:hover {
  background: #f4f6fd;
  color: var(--brand-primary);
}

.thread-action .el-icon {
  font-size: 15px;
  color: #9aa5bd;
}

.thread-action:hover .el-icon {
  color: var(--brand-primary);
}

/* 底部用户卡片 */
.sidebar-footer {
  flex-shrink: 0;
  padding: 12px 14px 14px;
  border-top: 1px solid #eef1f7;
}

.user-card {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 10px;
  border-radius: 12px;
  background: #f7f8fc;
}

.user-avatar {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  background: var(--brand-gradient);
  color: #fff;
  font-size: 14px;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.user-text {
  flex: 1;
  min-width: 0;
}

.user-name {
  font-size: 13.5px;
  font-weight: 600;
  color: #1f2937;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.user-role {
  margin-top: 1px;
  font-size: 11.5px;
  color: #22b573;
}

.logout-btn {
  width: 30px;
  height: 30px;
  border: none;
  border-radius: 8px;
  background: transparent;
  color: #6b7280;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: all 0.15s ease;
}

.logout-btn:hover {
  background: #fff0f0;
  color: #e5484d;
}

/* ---------- 主区域 ---------- */
.main-area {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.topbar {
  flex-shrink: 0;
  height: 56px;
  padding: 0 20px;
  display: flex;
  align-items: center;
  gap: 12px;
  background: rgba(255, 255, 255, 0.86);
  backdrop-filter: blur(8px);
  border-bottom: 1px solid #e8ecf5;
}

.menu-btn {
  display: none;
  width: 38px;
  height: 38px;
  border: none;
  border-radius: 10px;
  background: #f3f5fb;
  color: #374151;
  align-items: center;
  justify-content: center;
  cursor: pointer;
}

.topbar-title {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}

.page-title {
  font-size: 16px;
  font-weight: 700;
  color: #111827;
  white-space: nowrap;
}

.streaming-tag {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 3px 10px;
  border-radius: 999px;
  background: #eef2ff;
  color: var(--brand-primary);
  font-size: 12px;
  font-weight: 600;
}

.pulse-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--brand-primary);
  animation: pulse 1.2s ease-in-out infinite;
}

@keyframes pulse {
  0%,
  100% {
    opacity: 0.35;
    transform: scale(0.85);
  }
  50% {
    opacity: 1;
    transform: scale(1.15);
  }
}

.main-content {
  flex: 1;
  min-height: 0;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.sidebar-mask {
  display: none;
}

/* ---------- 移动端 ---------- */
@media (max-width: 860px) {
  .sidebar {
    position: fixed;
    top: 0;
    bottom: 0;
    left: 0;
    transform: translateX(-100%);
    transition: transform 0.25s ease;
    box-shadow: var(--shadow-lg);
  }

  .sidebar.is-open {
    transform: translateX(0);
  }

  .sidebar-mask {
    display: block;
    position: fixed;
    inset: 0;
    background: rgba(15, 23, 42, 0.35);
    z-index: 25;
  }

  .menu-btn {
    display: inline-flex;
  }

  .topbar {
    padding: 0 14px;
  }
}
</style>
