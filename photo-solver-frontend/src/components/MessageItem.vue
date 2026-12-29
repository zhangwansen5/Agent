<template>
  <div class="message-row fade-in-up" :class="isUser ? 'is-user' : 'is-assistant'">
    <!-- 用户消息 -->
    <template v-if="isUser">
      <div class="user-block">
        <div v-if="message.image_url" class="user-image">
          <el-image
            :src="message.image_url"
            :preview-src-list="[message.image_url]"
            fit="cover"
            preview-teleported
            hide-on-click-modal
          >
            <template #error>
              <div class="image-fallback">
                <el-icon><Picture /></el-icon>
                <span>图片加载失败</span>
              </div>
            </template>
          </el-image>
        </div>
        <div v-if="message.content" class="user-bubble">{{ message.content }}</div>
      </div>
      <div class="avatar avatar-user" :title="authStore.displayName">{{ authStore.initial }}</div>
    </template>

    <!-- 助手消息 -->
    <template v-else>
      <div class="avatar avatar-ai">
        <BrandMark :size="34" />
      </div>
      <div class="assistant-col">
        <div class="assistant-card" :class="{ 'is-streaming': message.streaming, 'has-error': !!message.error }">
          <div class="assistant-head">
            <span class="assistant-name">识题助手</span>
            <span class="assistant-badge">AI Agent</span>
            <span v-if="message.created_at && !message.streaming" class="assistant-time">
              {{ formatTime(message.created_at) }}
            </span>
          </div>

          <!-- 推理过程：当前阶段 + 工具调用（联网搜索 / 收藏工具） -->
          <div v-if="showProcess" class="process-panel">
            <div v-if="message.streaming && statusText" class="status-line">
              <span class="status-spinner"></span>
              <span>{{ statusText }}</span>
            </div>
            <ToolCallCard v-for="tool in message.tools" :key="tool.id" :tool="tool" />
          </div>

          <!-- 还没有任何输出时的思考占位 -->
          <div v-if="!message.content && !message.error && message.streaming" class="thinking">
            <span class="thinking-dots"><i></i><i></i><i></i></span>
            <span>正在思考{{ statusText ? ` · ${statusText}` : '…' }}</span>
          </div>

          <!-- Markdown 解析结果 -->
          <MarkdownView v-if="message.content" class="assistant-content" :content="message.content" />

          <div v-if="message.error" class="msg-error">
            <el-icon><WarningFilled /></el-icon>
            <span>{{ message.error }}</span>
          </div>
          <div v-if="message.stopped" class="msg-stopped">已停止生成</div>

          <!-- 结果操作 -->
          <div v-if="!message.streaming && message.content" class="assistant-actions">
            <button type="button" class="action-btn" @click="handleCopy">
              <el-icon><component :is="copied ? Check : CopyDocument" /></el-icon>
              <span>{{ copied ? '已复制' : '复制解析' }}</span>
            </button>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { ElMessage } from 'element-plus'
import {
  Check,
  CopyDocument,
  WarningFilled,
  Picture,
} from '@element-plus/icons-vue'
import BrandMark from './BrandMark.vue'
import MarkdownView from './MarkdownView.vue'
import ToolCallCard from './ToolCallCard.vue'
import { useAuthStore } from '@/stores/auth'
import { STATUS_STAGE_LABELS } from '@/utils/constants'
import { copyText, formatTime } from '@/utils/format'

const props = defineProps({
  message: { type: Object, required: true },
})

const authStore = useAuthStore()

const copied = ref(false)

const isUser = computed(() => props.message.role === 'user')

const statusText = computed(() => {
  const status = props.message.status
  if (!status) return ''
  return status.message || STATUS_STAGE_LABELS[status.stage] || ''
})

const showProcess = computed(() => {
  if (props.message.tools?.length) return true
  return Boolean(props.message.streaming && statusText.value)
})

async function handleCopy() {
  try {
    await copyText(props.message.content)
    copied.value = true
    ElMessage.success('解析内容已复制')
    setTimeout(() => {
      copied.value = false
    }, 1800)
  } catch {
    ElMessage.error('复制失败，请手动选择文本复制')
  }
}
</script>

<style scoped>
.message-row {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  margin-bottom: 26px;
}

.message-row.is-user {
  justify-content: flex-end;
}

/* ---------- 头像 ---------- */
.avatar {
  flex-shrink: 0;
  width: 36px;
  height: 36px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.avatar-user {
  background: linear-gradient(135deg, #4f6ef7 0%, #7c3aed 100%);
  color: #fff;
  font-weight: 700;
  font-size: 15px;
  box-shadow: 0 4px 12px rgba(79, 110, 247, 0.28);
}

.avatar-ai {
  width: 34px;
  height: 34px;
}

/* ---------- 用户消息 ---------- */
.user-block {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 8px;
  max-width: 76%;
}

.user-bubble {
  background: linear-gradient(135deg, #4f6ef7 0%, #6d5cf6 100%);
  color: #fff;
  padding: 11px 16px;
  border-radius: 18px 18px 4px 18px;
  font-size: 15px;
  line-height: 1.65;
  white-space: pre-wrap;
  word-break: break-word;
  box-shadow: 0 6px 18px rgba(79, 110, 247, 0.24);
}

.user-image {
  width: 220px;
  max-width: 100%;
  border-radius: 14px;
  overflow: hidden;
  border: 1px solid #e5e7eb;
  background: #fff;
  box-shadow: var(--shadow-sm);
}

.user-image :deep(.el-image) {
  display: block;
  width: 100%;
  max-height: 280px;
}

.user-image :deep(img) {
  display: block;
  width: 100%;
  object-fit: cover;
}

.image-fallback {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6px;
  height: 120px;
  color: var(--text-muted);
  font-size: 12px;
  background: #f8fafc;
}

/* ---------- 助手消息 ---------- */
.assistant-col {
  flex: 1;
  min-width: 0;
}

.assistant-card {
  background: #fff;
  border: 1px solid #e9ecf5;
  border-radius: 4px 18px 18px 18px;
  padding: 16px 20px 14px;
  box-shadow: var(--shadow-sm);
  max-width: 100%;
}

.assistant-card.has-error {
  border-color: #fbd5d5;
}

.assistant-head {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 10px;
}

.assistant-name {
  font-size: 14.5px;
  font-weight: 700;
  color: #111827;
}

.assistant-badge {
  font-size: 11px;
  font-weight: 600;
  color: var(--brand-primary);
  background: var(--brand-gradient-soft);
  padding: 2px 8px;
  border-radius: 999px;
  letter-spacing: 0.2px;
}

.assistant-time {
  margin-left: auto;
  font-size: 12px;
  color: var(--text-muted);
}

/* 推理过程面板 */
.process-panel {
  margin: 4px 0 12px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.status-line {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  color: #4b5563;
  padding: 7px 10px;
  background: #f5f7ff;
  border-radius: 8px;
}

.status-spinner {
  width: 13px;
  height: 13px;
  border-radius: 50%;
  border: 2px solid #cbd5fd;
  border-top-color: var(--brand-primary);
  animation: spinner-rotate 0.8s linear infinite;
  flex-shrink: 0;
}

/* 思考中动画 */
.thinking {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 14px;
  color: var(--text-secondary);
  padding: 4px 0 2px;
}

.thinking-dots {
  display: inline-flex;
  gap: 4px;
}

.thinking-dots i {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--brand-primary);
  animation: dot-bounce 1.2s ease-in-out infinite;
}

.thinking-dots i:nth-child(2) {
  animation-delay: 0.15s;
}

.thinking-dots i:nth-child(3) {
  animation-delay: 0.3s;
}

@keyframes dot-bounce {
  0%,
  60%,
  100% {
    transform: translateY(0);
    opacity: 0.45;
  }
  30% {
    transform: translateY(-4px);
    opacity: 1;
  }
}

/* 流式输出时的光标 */
.assistant-card.is-streaming .assistant-content :deep(.markdown-body > :last-child::after) {
  content: '▍';
  display: inline-block;
  margin-left: 2px;
  color: var(--brand-primary);
  animation: cursor-blink 1s steps(1) infinite;
  font-weight: 400;
}

@keyframes cursor-blink {
  50% {
    opacity: 0;
  }
}

/* 错误与停止提示 */
.msg-error {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  margin-top: 8px;
  padding: 10px 12px;
  border-radius: 10px;
  background: #fff5f5;
  border: 1px solid #fde2e2;
  color: #d03050;
  font-size: 13.5px;
  line-height: 1.6;
  word-break: break-word;
}

.msg-error .el-icon {
  margin-top: 2px;
  flex-shrink: 0;
}

.msg-stopped {
  margin-top: 8px;
  font-size: 12px;
  color: var(--text-muted);
}

/* 底部操作 */
.assistant-actions {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 12px;
  padding-top: 10px;
  border-top: 1px dashed #eef1f6;
}

.action-btn {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  border: none;
  background: transparent;
  color: var(--text-secondary);
  font-size: 12.5px;
  padding: 5px 9px;
  border-radius: 7px;
  cursor: pointer;
  transition: all 0.15s ease;
}

.action-btn:hover:not(:disabled) {
  background: #f1f4fb;
  color: var(--brand-primary);
}

.action-btn:disabled {
  cursor: not-allowed;
  opacity: 0.7;
}

.action-btn .is-loading {
  animation: spinner-rotate 1s linear infinite;
}

@media (max-width: 640px) {
  .avatar-user {
    display: none;
  }

  .user-block {
    max-width: 88%;
  }

  .assistant-card {
    padding: 13px 14px 12px;
  }

  .message-row {
    gap: 8px;
  }

  .avatar-ai {
    display: none;
  }
}
</style>
