<template>
  <div class="tool-card" :class="`is-${tool.status}`">
    <div class="tool-head">
      <span class="tool-icon">
        <el-icon><component :is="iconComponent" /></el-icon>
      </span>
      <span class="tool-label">{{ tool.label || tool.name }}</span>
      <span v-if="queryText" class="tool-query">“{{ queryText }}”</span>
      <span class="tool-status">
        <template v-if="tool.status === 'running'">
          <span class="mini-spinner"></span>{{ runningText }}
        </template>
        <template v-else-if="tool.status === 'error' && !tool.error">
          <el-icon class="status-icon is-error"><CircleCloseFilled /></el-icon>执行失败
        </template>
        <template v-else-if="tool.status === 'done'">
          <el-icon class="status-icon is-success"><CircleCheckFilled /></el-icon>{{ doneText }}
        </template>
      </span>
    </div>

    <!-- 联网搜索返回的参考链接 -->
    <div v-if="results.length" class="tool-results">
      <a
        v-for="(item, index) in visibleResults"
        :key="index"
        class="result-item"
        :href="item.url || '#'"
        target="_blank"
        rel="noopener noreferrer"
      >
        <span class="result-index">{{ index + 1 }}</span>
        <span class="result-main">
          <span class="result-title">{{ item.title || item.url || '搜索结果' }}</span>
          <span v-if="item.snippet" class="result-snippet">{{ item.snippet }}</span>
          <span v-if="item.url" class="result-url">{{ getHost(item.url) }}</span>
        </span>
      </a>
      <button v-if="results.length > 2" type="button" class="results-toggle" @click="expanded = !expanded">
        {{ expanded ? '收起' : `展开全部 ${results.length} 条结果` }}
      </button>
    </div>

    <!-- 其他工具的文本结果（如查看收藏列表） -->
    <div v-else-if="resultText && tool.status !== 'error'" class="tool-result-text">{{ resultText }}</div>

    <div v-if="tool.error" class="tool-error">{{ tool.error }}</div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { getHost } from '@/utils/format'

const props = defineProps({
  tool: { type: Object, required: true },
})

const expanded = ref(false)

const ICONS = {
  web_search: 'Search',
  add_favorite: 'Star',
  list_favorites: 'Tickets',
}

const iconComponent = computed(() => ICONS[props.tool.name] || 'Tools')

const queryText = computed(() => {
  const args = props.tool.arguments
  if (!args || typeof args !== 'object') return ''
  return args.query || args.keyword || args.question || args.title || ''
})

const results = computed(() => {
  if (Array.isArray(props.tool.results)) {
    return props.tool.results.filter((item) => item && (item.title || item.url || item.snippet))
  }
  return []
})

const visibleResults = computed(() => (expanded.value ? results.value : results.value.slice(0, 2)))

const resultText = computed(() => {
  const value = props.tool.result
  if (value == null || value === '') return ''
  if (typeof value === 'string') return value
  try {
    return JSON.stringify(value, null, 2)
  } catch {
    return String(value)
  }
})

const runningText = computed(() => {
  if (props.tool.name === 'web_search') return '检索中…'
  if (props.tool.name === 'add_favorite') return '收藏中…'
  if (props.tool.name === 'list_favorites') return '查询中…'
  return '执行中…'
})

const doneText = computed(() => {
  if (props.tool.name === 'web_search' && results.value.length) return `已找到 ${results.value.length} 条结果`
  if (props.tool.name === 'add_favorite') return '已加入收藏'
  if (props.tool.name === 'list_favorites') return '已获取列表'
  return '完成'
})
</script>

<style scoped>
.tool-card {
  border: 1px solid #e6eaf5;
  background: #fafbff;
  border-radius: 10px;
  padding: 10px 12px;
  font-size: 13px;
  color: #4b5563;
}

.tool-card + .tool-card {
  margin-top: 8px;
}

.tool-card.is-error {
  border-color: #fde2e1;
  background: #fff8f8;
}

.tool-head {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}

.tool-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  border-radius: 7px;
  background: #eef2ff;
  color: var(--brand-primary);
  font-size: 14px;
  flex-shrink: 0;
}

.tool-label {
  font-weight: 600;
  color: #1f2937;
  flex-shrink: 0;
}

.tool-query {
  flex: 1;
  min-width: 0;
  color: #6b7280;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.tool-status {
  margin-left: auto;
  display: inline-flex;
  align-items: center;
  gap: 4px;
  flex-shrink: 0;
  font-size: 12px;
  color: #6b7280;
  white-space: nowrap;
}

.status-icon.is-success {
  color: #22b573;
  font-size: 14px;
}

.status-icon.is-error {
  color: #e5484d;
  font-size: 14px;
}

.mini-spinner {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  border: 2px solid #cbd5fd;
  border-top-color: var(--brand-primary);
  animation: spinner-rotate 0.8s linear infinite;
}

.tool-results {
  margin-top: 8px;
  padding-top: 8px;
  border-top: 1px dashed #e3e8f4;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.result-item {
  display: flex;
  gap: 8px;
  align-items: flex-start;
  padding: 6px 8px;
  border-radius: 8px;
  color: inherit;
  transition: background 0.15s ease;
}

.result-item:hover {
  background: #eef2ff;
}

.result-index {
  flex-shrink: 0;
  width: 18px;
  height: 18px;
  margin-top: 1px;
  border-radius: 50%;
  background: #e0e7ff;
  color: #4f46e5;
  font-size: 11px;
  font-weight: 700;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.result-main {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.result-title {
  color: #2b4acb;
  font-weight: 500;
  line-height: 1.45;
}

.result-item:hover .result-title {
  text-decoration: underline;
}

.result-snippet {
  color: #6b7280;
  font-size: 12px;
  line-height: 1.5;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.result-url {
  color: #9ca3af;
  font-size: 11px;
}

.results-toggle {
  align-self: flex-start;
  border: none;
  background: transparent;
  color: var(--brand-primary);
  font-size: 12px;
  padding: 2px 4px;
  cursor: pointer;
}

.results-toggle:hover {
  text-decoration: underline;
}

.tool-result-text {
  margin-top: 8px;
  padding-top: 8px;
  border-top: 1px dashed #e3e8f4;
  white-space: pre-wrap;
  word-break: break-word;
  line-height: 1.6;
  color: #4b5563;
  max-height: 150px;
  overflow-y: auto;
}

.tool-error {
  margin-top: 6px;
  color: #d03050;
  font-size: 12px;
  line-height: 1.5;
}

.tool-card.is-error .tool-status {
  color: #d03050;
  max-width: 60%;
  overflow: hidden;
  text-overflow: ellipsis;
}
</style>
