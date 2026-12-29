<template>
  <div class="chat-view">
    <div ref="scrollRef" class="chat-scroll" @scroll.passive="onScroll">
      <div class="chat-inner">
        <!-- 空状态：还没有任何消息 -->
        <EmptyState
          v-if="showEmpty"
          @upload="handleEmptyUpload"
          @camera="handleEmptyCamera"
          @pick="handlePickExample"
        />

        <!-- 历史消息加载中 -->
        <div v-else-if="chatStore.messagesLoading" class="history-loading">
          <div class="skeleton-row is-right">
            <el-skeleton animated :rows="0">
              <template #template>
                <el-skeleton-item variant="text" style="width: 240px; height: 42px; border-radius: 16px" />
              </template>
            </el-skeleton>
          </div>
          <div class="skeleton-row">
            <el-skeleton animated :rows="3" />
          </div>
        </div>

        <!-- 消息列表 -->
        <template v-else>
          <MessageItem
            v-for="message in chatStore.messages"
            :key="message.id"
            :message="message"
          />
        </template>

        <div ref="bottomRef" class="bottom-anchor"></div>
      </div>

      <!-- 拖拽上传遮罩 -->
      <transition name="fade">
        <div v-if="dragging" class="drop-overlay">
          <div class="drop-box">
            <el-icon :size="42"><UploadFilled /></el-icon>
            <div class="drop-title">松开鼠标，上传题目图片</div>
            <div class="drop-sub">支持 JPG / PNG / WebP / GIF，单张不超过 10MB</div>
          </div>
        </div>
      </transition>
    </div>

    <!-- 底部输入区 -->
    <div class="chat-footer">
      <ChatInput
        ref="inputRef"
        :loading="chatStore.sending || chatStore.streaming"
        :sending="chatStore.sending && !chatStore.streaming"
        :streaming="chatStore.streaming"
        :uploading="chatStore.uploading"
        @send="handleSend"
        @stop="handleStop"
        @quick="handlePickExample"
      />
      <p class="footer-note">解析内容由 AI 生成，仅供参考，请自行核对关键步骤</p>
    </div>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import EmptyState from '@/components/EmptyState.vue'
import MessageItem from '@/components/MessageItem.vue'
import ChatInput from '@/components/ChatInput.vue'
import { useChatStore } from '@/stores/chat'

const route = useRoute()
const chatStore = useChatStore()

const scrollRef = ref(null)
const bottomRef = ref(null)
const inputRef = ref(null)
const dragging = ref(false)
const stickToBottom = ref(true)

const showEmpty = computed(
  () => !chatStore.messagesLoading && chatStore.messages.length === 0,
)

/* ---------- 滚动控制 ---------- */
function scrollToBottom(smooth = false) {
  const el = scrollRef.value
  if (!el) return
  const top = el.scrollHeight - el.clientHeight
  if (smooth) el.scrollTo({ top, behavior: 'smooth' })
  else el.scrollTop = top
}

function onScroll() {
  const el = scrollRef.value
  if (!el) return
  stickToBottom.value = el.scrollHeight - el.scrollTop - el.clientHeight < 120
}

// 消息内容变化（新增消息 / 流式 token）时自动跟随到底部
watch(
  () => chatStore.messages,
  () => {
    if (!stickToBottom.value) return
    nextTick(() => scrollToBottom())
  },
  { deep: true },
)

/* ---------- 进入聊天页：加载当前 thread_id 的历史消息 ---------- */
watch(
  () => route.name,
  async (name) => {
    if (name !== 'chat') return
    // 进入聊天页：恢复滚动位置并聚焦输入框
    if (chatStore.messages.length) {
      stickToBottom.value = false
      await nextTick()
      scrollToBottom()
    } else if (!chatStore.messagesLoading && !chatStore.messagesLoading) {
      inputRef.value?.focus?.()
    }
  },
)

// 历史消息加载完成时滚到底部
watch(
  () => chatStore.messagesLoading,
  async (loading) => {
    if (!loading && chatStore.messages.length) {
      await nextTick()
      scrollToBottom()
    }
  },
)

/* ---------- 发送 / 停止 ---------- */
async function handleSend(payload) {
  stickToBottom.value = true
  const ok = await chatStore.send({
    text: payload.text,
    file: payload.file || null,
  })
  // 发送失败（例如图片上传失败）：把内容还给输入框，方便重试
  if (ok === false) {
    if (payload.file) inputRef.value?.attachFile?.(payload.file)
    else if (payload.text) inputRef.value?.restoreText?.(payload.text)
  }
}

function handleStop() {
  chatStore.stopStreaming()
}

function handlePickExample(text) {
  if (chatStore.sending || chatStore.streaming) {
    ElMessage.info('请等待当前解析完成，或点击“停止”后再试')
    return
  }
  handleSend({ text, file: null })
}

function handleEmptyUpload() {
  // 打开文件选择框，选好后图片会出现在输入框中，点击发送即可
  inputRef.value?.openFilePicker?.()
}

function handleEmptyCamera() {
  inputRef.value?.openCamera?.()
}

/* ---------- 拖拽上传 ---------- */
// 如果拖放目标在输入框（.composer）内部，交给 ChatInput 处理（已 stop 阻止冒泡）
function isInsideComposer(event) {
  return Boolean(event.target?.closest?.('.composer'))
}

function onDrop(event) {
  dragging.value = false
  if (isInsideComposer(event)) return
  const file = event.dataTransfer?.files?.[0]
  if (!file) return
  if (chatStore.sending || chatStore.streaming) {
    ElMessage.info('当前正在解析中，请稍候再上传')
    return
  }
  inputRef.value?.attachFile?.(file)
}

/* ---------- 拖拽事件（给外层容器） ---------- */
function onWindowDragOver(event) {
  if (!event.dataTransfer?.types?.includes('Files')) return
  if (isInsideComposer(event)) return
  if (chatStore.sending || chatStore.streaming) return
  dragging.value = true
}

function onWindowDragLeave(event) {
  // 鼠标离开浏览器窗口
  if (event.clientX <= 0 || event.clientY <= 0 || event.clientX >= window.innerWidth || event.clientY >= window.innerHeight) {
    dragging.value = false
  }
}

function onWindowDrop(event) {
  // 阻止浏览器直接打开拖进来的图片文件
  event.preventDefault()
  onDrop(event)
}

onMounted(() => {
  window.addEventListener('dragover', onWindowDragOver)
  window.addEventListener('dragleave', onWindowDragLeave)
  window.addEventListener('drop', onWindowDrop)
  if (!chatStore.messagesLoading) {
    nextTick(() => inputRef.value?.focus?.())
  }
})

onBeforeUnmount(() => {
  window.removeEventListener('dragover', onWindowDragOver)
  window.removeEventListener('dragleave', onWindowDragLeave)
  window.removeEventListener('drop', onWindowDrop)
})
</script>

<style scoped>
.chat-view {
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 0;
  position: relative;
  background: var(--bg-page);
}

.chat-scroll {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 28px 24px 8px;
  scroll-behavior: auto;
}

.chat-inner {
  width: 100%;
  max-width: 820px;
  margin: 0 auto;
}

.bottom-anchor {
  height: 1px;
}

/* 历史加载骨架 */
.history-loading {
  padding-top: 12px;
}

.skeleton-row {
  margin-bottom: 26px;
}

.skeleton-row.is-right {
  display: flex;
  justify-content: flex-end;
}

/* 拖拽遮罩 */
.drop-overlay {
  position: fixed;
  inset: 0;
  z-index: 50;
  background: rgba(79, 110, 247, 0.12);
  backdrop-filter: blur(3px);
  display: flex;
  align-items: center;
  justify-content: center;
  pointer-events: none;
}

.drop-box {
  padding: 36px 56px;
  border-radius: 22px;
  border: 2px dashed var(--brand-primary);
  background: rgba(255, 255, 255, 0.95);
  color: var(--brand-primary);
  text-align: center;
  box-shadow: var(--shadow-lg);
}

.drop-title {
  margin-top: 10px;
  font-size: 17px;
  font-weight: 700;
  color: #1f2937;
}

.drop-sub {
  margin-top: 6px;
  font-size: 12.5px;
  color: var(--text-secondary);
}

/* 底部输入区 */
.chat-footer {
  flex-shrink: 0;
  padding: 6px 24px 14px;
  background: linear-gradient(180deg, rgba(244, 246, 251, 0) 0%, var(--bg-page) 18%);
}

.footer-note {
  margin: 6px 0 0;
  text-align: center;
  font-size: 11.5px;
  color: var(--text-muted);
}

@media (max-width: 640px) {
  .chat-scroll {
    padding: 16px 12px 4px;
  }

  .chat-footer {
    padding: 4px 10px 10px;
  }

  .footer-note {
    display: none;
  }
}
</style>
