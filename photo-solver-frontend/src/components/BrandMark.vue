<template>
  <span class="brand-mark" :style="{ width: `${size}px`, height: `${size}px`, borderRadius: `${size * 0.28}px` }">
    <svg viewBox="0 0 64 64" width="100%" height="100%" aria-hidden="true">
      <defs>
        <linearGradient :id="gradId" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stop-color="#5b7cfa" />
          <stop offset="1" stop-color="#8b5cf6" />
        </linearGradient>
      </defs>
      <rect width="64" height="64" rx="18" :fill="`url(#${gradId})`" />
      <!-- 取景框四角 -->
      <path
        d="M17 27v-7a3 3 0 0 1 3-3h7M37 17h7a3 3 0 0 1 3 3v7M47 37v7a3 3 0 0 1-3 3h-7M27 47h-7a3 3 0 0 1-3-3v-7"
        stroke="#ffffff"
        stroke-width="3.4"
        fill="none"
        stroke-linecap="round"
      />
      <!-- 中间星光 -->
      <path
        d="M32 20.5l3.1 8.4 8.4 3.1-8.4 3.1L32 43.5l-3.1-8.4-8.4-3.1 8.4-3.1z"
        fill="#ffffff"
      />
    </svg>
  </span>
</template>

<script setup>
defineProps({
  size: { type: Number, default: 36 },
})

// 每个实例使用独立渐变 id，避免同页多个 logo 冲突
const gradId = `bm-grad-${Math.random().toString(36).slice(2, 8)}`
</script>

<style scoped>
.brand-mark {
  display: inline-flex;
  flex-shrink: 0;
  overflow: hidden;
  box-shadow: 0 4px 12px rgba(79, 110, 247, 0.3);
}
</style>
