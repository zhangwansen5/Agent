<template>
  <div class="composer-wrap">
    <!-- 快捷指令 -->
    <div class="quick-prompts">
      <button
        v-for="item in quickPrompts"
        :key="item.label"
        type="button"
        class="quick-chip"
        :disabled="loading"
        @click="emit('quick', item.text)"
      >
        <el-icon><MagicStick /></el-icon>
        <span>{{ item.label }}</span>
      </button>
    </div>

    <div
      class="composer"
      :class="{ 'is-dragging': dragging, 'is-loading': loading, 'has-image': !!pendingFile }"
      @dragover.prevent.stop="onDragOver"
      @dragleave.prevent.stop="onDragLeave"
      @drop.prevent.stop="onDrop"
    >
      <!-- 待发送的题目图片预览 -->
      <div v-if="pendingFile" class="pending-image">
        <img :src="pendingPreview" alt="待上传的题目图片" />
        <div class="pending-info">
          <div class="pending-name">{{ pendingFile.name }}</div>
          <div class="pending-meta">
            {{ formatFileSize(pendingFile.size) }} · 发送后由 Agent 识别题干
          </div>
        </div>
        <el-icon v-if="uploading" class="pending-uploading is-loading"><Loading /></el-icon>
        <button v-else type="button" class="pending-remove" title="移除图片" @click="clearImage">
          <el-icon><Close /></el-icon>
        </button>
      </div>

      <!-- 相机 + 文本框 + 发送 -->
      <div class="composer-row">
        <el-tooltip content="拍照 / 上传题目图片（也可拖拽或粘贴到此处）" placement="top" :show-after="300">
          <button
            type="button"
            class="photo-btn"
            :disabled="loading"
            :aria-label="pendingFile ? '更换题目图片' : '上传题目图片'"
            @click="triggerFileInput"
          >
            <el-icon :size="22"><Camera /></el-icon>
          </button>
        </el-tooltip>

        <textarea
          ref="textareaRef"
          v-model="text"
          class="composer-textarea"
          rows="1"
          :disabled="uploading"
          :placeholder="
            pendingFile
              ? '可补充要求，例如：只讲第二小题 / 用初中方法（可选）'
              : '输入题目文字，或点击左侧相机图标上传题目图片…'
          "
          @input="autoResize"
          @keydown="onKeydown"
          @paste="onPaste"
        ></textarea>

        <button v-if="streaming" type="button" class="send-btn is-stop" title="停止生成" @click="emit('stop')">
          <span class="stop-square"></span>
          <span class="send-text">停止</span>
        </button>
        <button
          v-else
          type="button"
          class="send-btn"
          :disabled="!canSend"
          :title="canSend ? '发送（Enter）' : '请输入题目文字或上传题目图片'"
          @click="handleSend"
        >
          <el-icon v-if="uploading || sending" :size="18" class="is-loading"><Loading /></el-icon>
          <el-icon v-else :size="18"><Promotion /></el-icon>
          <span class="send-text">{{ uploading ? '上传中' : sending ? '发送中' : '发送' }}</span>
        </button>
      </div>
    </div>

    <div class="composer-tip">
      <span>Enter 发送 · Shift + Enter 换行</span>
      <span class="dot">·</span>
      <span>支持 JPG / PNG / WebP，单张不超过 10MB</span>
    </div>

    <!-- 文件选择 / 拍照 输入框（同一入口，手机端会自动提示选择相机或相册） -->
    <input
      ref="fileInputRef"
      type="file"
      class="hidden-input"
      :accept="IMAGE_ACCEPT"
      @change="onFileChange"
    />
    <input
      ref="cameraInputRef"
      type="file"
      class="hidden-input"
      accept="image/*"
      capture="environment"
      @change="onFileChange"
    />
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { IMAGE_ACCEPT, QUICK_PROMPTS } from '@/utils/constants'
import { formatFileSize, validateImageFile } from '@/utils/format'

const props = defineProps({
  /** 是否正在发送 / 上传 / 流式输出 */
  loading: { type: Boolean, default: false },
  /** 是否正在发送请求（上传 / 等待首包，此时尚未开始流式输出） */
  sending: { type: Boolean, default: false },
  /** 是否正在流式输出（为 true 时发送按钮变为“停止”） */
  streaming: { type: Boolean, default: false },
  /** 是否正在上传图片 */
  uploading: { type: Boolean, default: false },
})

const emit = defineEmits(['send', 'stop', 'quick'])

const quickPrompts = QUICK_PROMPTS

const text = ref('')
const pendingFile = ref(null)
const pendingPreview = ref('')
const dragging = ref(false)
const fileInputRef = ref(null)
const cameraInputRef = ref(null)
const textareaRef = ref(null)

const canSend = computed(() => !props.loading && (text.value.trim().length > 0 || Boolean(pendingFile.value)))

function autoResize() {
  const el = textareaRef.value
  if (!el) return
  el.style.height = 'auto'
  el.style.height = `${Math.min(el.scrollHeight, 180)}px`
}

watch(
  () => props.loading,
  (loading) => {
    if (!loading) nextTick(autoResize)
  },
)

onMounted(autoResize)

/* ---------- 图片选择 ---------- */
function triggerFileInput() {
  if (props.loading) return
  // 桌面端直接弹出文件选择框；移动端由浏览器自动提供“拍照 / 从相册选择”
  fileInputRef.value?.click()
}

function setImage(file) {
  const error = validateImageFile(file)
  if (error) {
    ElMessage.warning(error)
    return
  }
  clearImage()
  pendingFile.value = file
  pendingPreview.value = URL.createObjectURL(file)
  nextTick(autoResize)
}

function clearImage() {
  if (pendingPreview.value) URL.revokeObjectURL(pendingPreview.value)
  pendingFile.value = null
  pendingPreview.value = ''
}

function onFileChange(event) {
  const file = event.target.files?.[0]
  if (file) setImage(file)
  event.target.value = '' // 允许再次选择同一个文件
}

function onDragOver() {
  if (!props.loading) dragging.value = true
}

function onDragLeave(event) {
  if (!event.currentTarget.contains(event.relatedTarget)) dragging.value = false
}

function onDrop(event) {
  dragging.value = false
  if (props.loading) return
  const file = event.dataTransfer?.files?.[0]
  if (file) setImage(file)
}

function onPaste(event) {
  if (props.loading) return
  const files = event.clipboardData?.files
  if (files && files.length) {
    event.preventDefault()
    setImage(files[0])
  }
}

/* ---------- 发送 ---------- */
function handleSend() {
  if (!canSend.value) return
  const payload = {
    text: text.value.trim(),
    file: pendingFile.value,
  }
  text.value = ''
  clearImage()
  nextTick(autoResize)
  // 发送失败时，父组件会调用 restoreText / attachFile 把内容还给输入框
  emit('send', payload)
}

function onKeydown(event) {
  // 中文输入法选词状态下的 Enter 不触发发送
  if (event.key === 'Enter' && !event.shiftKey && !event.isComposing && event.keyCode !== 229) {
    event.preventDefault()
    if (props.loading) return
    handleSend()
  }
}

defineExpose({
  clearImage,
  attachFile: (file) => setImage(file),
  restoreText: (value) => {
    text.value = value
    nextTick(autoResize)
  },
  focus: () => textareaRef.value?.focus(),
  openFilePicker: () => {
    if (!props.loading) fileInputRef.value?.click()
  },
  openCamera: () => {
    if (!props.loading) cameraInputRef.value?.click()
  },
})
</script>

<style scoped>
.composer-wrap {
  width: 100%;
  max-width: 820px;
  margin: 0 auto;
}

/* 快捷指令 */
.quick-prompts {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 10px;
}

.quick-chip {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 5px 12px;
  border-radius: 999px;
  border: 1px solid #dfe5f5;
  background: #fff;
  color: #4b5563;
  font-size: 12.5px;
  cursor: pointer;
  transition: all 0.15s ease;
}

.quick-chip .el-icon {
  color: var(--brand-primary);
  font-size: 13px;
}

.quick-chip:hover:not(:disabled) {
  border-color: var(--brand-primary);
  color: var(--brand-primary);
  background: #f5f7ff;
}

.quick-chip:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

/* 输入区 */
.composer {
  background: #fff;
  border: 1.5px solid #e2e7f4;
  border-radius: 18px;
  padding: 10px 12px 10px 10px;
  box-shadow: 0 6px 24px rgba(15, 23, 42, 0.06);
  transition: border-color 0.2s ease, box-shadow 0.2s ease;
}

.composer:focus-within {
  border-color: var(--brand-primary);
  box-shadow: 0 6px 24px rgba(79, 110, 247, 0.14);
}

.composer.is-dragging {
  border-color: var(--brand-primary);
  border-style: dashed;
  background: #f5f7ff;
}

/* 待发送图片 */
.pending-image {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 10px;
  margin-bottom: 8px;
  border-radius: 12px;
  background: #f5f7ff;
  border: 1px solid #e4e9fb;
  animation: fade-in-up 0.2s ease-out;
}

.pending-image img {
  width: 52px;
  height: 52px;
  object-fit: cover;
  border-radius: 9px;
  flex-shrink: 0;
  background: #fff;
  border: 1px solid #e5e7eb;
}

.pending-info {
  flex: 1;
  min-width: 0;
}

.pending-name {
  font-size: 13.5px;
  font-weight: 600;
  color: #1f2937;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.pending-meta {
  margin-top: 3px;
  font-size: 12px;
  color: var(--text-secondary);
}

.pending-remove {
  flex-shrink: 0;
  width: 28px;
  height: 28px;
  border-radius: 50%;
  border: none;
  background: #fff;
  color: #6b7280;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  box-shadow: var(--shadow-sm);
  transition: all 0.15s ease;
}

.pending-remove:hover {
  color: #e5484d;
  background: #fff0f0;
}

.pending-uploading {
  font-size: 18px;
  color: var(--brand-primary);
}

.pending-uploading.is-loading {
  animation: spinner-rotate 1s linear infinite;
}

/* 输入行 */
.composer-row {
  display: flex;
  align-items: flex-end;
  gap: 8px;
}

.photo-btn {
  flex-shrink: 0;
  width: 40px;
  height: 40px;
  border-radius: 12px;
  border: none;
  background: #f1f4fd;
  color: var(--brand-primary);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: all 0.15s ease;
}

.photo-btn:hover:not(:disabled) {
  background: #e4eafd;
  transform: translateY(-1px);
}

.photo-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.composer-textarea {
  flex: 1;
  min-height: 40px;
  max-height: 180px;
  resize: none;
  border: none;
  outline: none;
  background: transparent;
  font-size: 15px;
  line-height: 1.6;
  color: var(--text-primary);
  padding: 8px 4px;
  font-family: inherit;
}

.composer-textarea::placeholder {
  color: #a3adc2;
}

.send-btn {
  flex-shrink: 0;
  height: 40px;
  padding: 0 16px;
  border-radius: 12px;
  border: none;
  background: var(--brand-gradient);
  color: #fff;
  font-size: 14px;
  font-weight: 600;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  cursor: pointer;
  box-shadow: 0 6px 16px rgba(79, 110, 247, 0.3);
  transition: all 0.15s ease;
}

.send-btn:hover:not(:disabled) {
  filter: brightness(1.05);
  transform: translateY(-1px);
}

.send-btn:disabled {
  background: #c7d0e8;
  box-shadow: none;
  cursor: not-allowed;
}

.send-btn.is-stop {
  background: #fff;
  color: #e5484d;
  border: 1.5px solid #fecaca;
  box-shadow: none;
}

.send-btn.is-stop:hover {
  background: #fff5f5;
}

.stop-square {
  width: 11px;
  height: 11px;
  border-radius: 2px;
  background: #e5484d;
}

.composer-tip {
  display: flex;
  justify-content: center;
  gap: 6px;
  margin-top: 9px;
  font-size: 12px;
  color: var(--text-muted);
}

.hidden-input {
  display: none;
}

@media (max-width: 640px) {
  .send-text {
    display: none;
  }

  .send-btn {
    width: 40px;
    padding: 0;
    justify-content: center;
  }

  .composer-tip span:nth-child(n + 2) {
    display: none;
  }
}
</style>
