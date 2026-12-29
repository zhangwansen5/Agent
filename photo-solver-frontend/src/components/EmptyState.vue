<template>
  <div class="empty-state fade-in-up">
    <!-- 插画：题目卡片 + 解析卡片 -->
    <div class="empty-art" aria-hidden="true">
      <svg viewBox="0 0 420 240" fill="none" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <linearGradient id="es-blob" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0" stop-color="#e8edff" />
            <stop offset="1" stop-color="#f1e9ff" />
          </linearGradient>
          <linearGradient id="es-brand" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0" stop-color="#4f6ef7" />
            <stop offset="1" stop-color="#7c3aed" />
          </linearGradient>
        </defs>

        <ellipse cx="210" cy="220" rx="150" ry="14" fill="#dbe3f8" opacity="0.7" />
        <circle cx="210" cy="112" r="94" fill="url(#es-blob)" />

        <!-- 左侧：题目卡片 -->
        <g transform="rotate(-4 140 112)">
          <rect x="54" y="44" width="178" height="140" rx="16" fill="#ffffff" stroke="#e3e8f7" stroke-width="2" />
          <circle cx="72" cy="62" r="4" fill="#f59e0b" />
          <circle cx="86" cy="62" r="4" fill="#4f6ef7" />
          <circle cx="100" cy="62" r="4" fill="#22b573" />
          <rect x="68" y="84" width="150" height="42" rx="10" fill="#f5f7ff" stroke="#c7d2fe" stroke-width="1.5" stroke-dasharray="6 5" />
          <text x="80" y="112" font-family="'PingFang SC', 'Microsoft YaHei', sans-serif" font-size="21" font-weight="700" fill="#1f2937">
            x² − 5x + 6 = 0
          </text>
          <rect x="72" y="140" width="112" height="8" rx="4" fill="#e5eaf8" />
          <rect x="72" y="156" width="86" height="8" rx="4" fill="#eef1fa" />
        </g>

        <!-- 右侧：解析卡片 -->
        <g transform="rotate(3 288 128)">
          <rect x="204" y="68" width="166" height="134" rx="16" fill="#ffffff" stroke="#e3e8f7" stroke-width="2" />
          <rect x="222" y="86" width="20" height="20" rx="6" fill="url(#es-brand)" />
          <path d="M227 96l3.2 3.2L236 93" stroke="#ffffff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
          <text x="250" y="101" font-family="'PingFang SC', 'Microsoft YaHei', sans-serif" font-size="14" font-weight="700" fill="#1f2937">
            解析步骤
          </text>
          <rect x="222" y="116" width="126" height="8" rx="4" fill="#e5eaf8" />
          <rect x="222" y="134" width="102" height="8" rx="4" fill="#eef1fa" />
          <rect x="222" y="152" width="116" height="8" rx="4" fill="#eef1fa" />
          <rect x="222" y="170" width="130" height="22" rx="11" fill="#eafaf1" />
          <text x="234" y="185" font-family="'PingFang SC', 'Microsoft YaHei', sans-serif" font-size="12" font-weight="700" fill="#128a5b">
            答案：x₁ = 2, x₂ = 3
          </text>
        </g>

        <!-- 相机徽标 -->
        <circle cx="223" cy="200" r="25" fill="url(#es-brand)" />
        <path
          d="M211 194h5l2.2-4h9.6l2.2 4h5a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2h-24a2 2 0 0 1-2-2v-10a2 2 0 0 1 2-2z"
          fill="#ffffff"
        />
        <circle cx="223" cy="201" r="5.4" fill="#4f6ef7" />
        <circle cx="223" cy="201" r="2.4" fill="#ffffff" />

        <!-- 装饰 -->
        <path d="M356 40l3.6 9 9 3.6-9 3.6-3.6 9-3.6-9-9-3.6 9-3.6z" fill="#f59e0b" />
        <path d="M30 108l2.6 6.4 6.4 2.6-6.4 2.6L30 126l-2.6-6.4L21 117l6.4-2.6z" fill="#7c3aed" opacity="0.65" />
        <circle cx="330" cy="36" r="4" fill="#4f6ef7" opacity="0.45" />
        <circle cx="388" cy="152" r="5" fill="#22b573" opacity="0.45" />
      </svg>
    </div>

    <h1 class="empty-title">拍下题目，让 AI 带你一步步解</h1>
    <p class="empty-desc">
      上传题目图片或直接输入文字，Agent 会识别题干、联网检索解题思路，并给出结构化的解析过程。
    </p>

    <div class="empty-actions">
      <el-button type="primary" size="large" class="cta-primary" @click="emit('upload')">
        <el-icon><Picture /></el-icon>
        <span>上传题目图片</span>
      </el-button>
      <el-button size="large" class="cta-ghost" @click="emit('camera')">
        <el-icon><Camera /></el-icon>
        <span>拍照识别</span>
      </el-button>
    </div>

    <div class="empty-examples">
      <div class="examples-title">或者，试着这样问</div>
      <div class="examples-grid">
        <button
          v-for="item in EXAMPLE_PROMPTS"
          :key="item.text"
          type="button"
          class="example-chip"
          @click="emit('pick', item.text)"
        >
          <el-icon><component :is="item.icon" /></el-icon>
          <span>{{ item.text }}</span>
        </button>
      </div>
    </div>

    <p class="empty-hint">
      支持 JPG / PNG / WebP / GIF，单张不超过 10MB · 也可以把图片直接拖进来或粘贴到输入框
    </p>
  </div>
</template>

<script setup>
import { EXAMPLE_PROMPTS } from '@/utils/constants'

const emit = defineEmits(['upload', 'camera', 'pick'])
</script>

<style scoped>
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  padding: 24px 16px 8px;
}

.empty-art {
  width: 100%;
  max-width: 400px;
  margin-bottom: 6px;
}

.empty-art svg {
  display: block;
  width: 100%;
  height: auto;
}

.empty-title {
  margin: 4px 0 10px;
  font-size: 26px;
  font-weight: 800;
  letter-spacing: 0.3px;
  color: #111827;
}

.empty-desc {
  margin: 0;
  max-width: 540px;
  font-size: 14.5px;
  line-height: 1.75;
  color: var(--text-secondary);
}

.empty-actions {
  display: flex;
  gap: 12px;
  margin-top: 24px;
  flex-wrap: wrap;
  justify-content: center;
}

.cta-primary {
  height: 46px;
  padding: 0 24px;
  border-radius: 13px;
  font-size: 15px;
  font-weight: 600;
  box-shadow: 0 10px 24px rgba(79, 110, 247, 0.32);
}

.cta-primary .el-icon {
  margin-right: 7px;
  font-size: 17px;
}

.cta-ghost {
  height: 46px;
  padding: 0 22px;
  border-radius: 13px;
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
  background: #fff;
  border: 1px solid #dde3f2;
}

.cta-ghost:hover {
  color: var(--brand-primary);
  border-color: var(--brand-primary);
  background: #f5f7ff;
}

.cta-ghost .el-icon {
  margin-right: 7px;
  font-size: 17px;
}

.empty-examples {
  margin-top: 28px;
  width: 100%;
  max-width: 560px;
}

.examples-title {
  font-size: 12.5px;
  color: var(--text-muted);
  letter-spacing: 0.4px;
  margin-bottom: 10px;
}

.examples-grid {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 8px;
}

.example-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 14px;
  border-radius: 999px;
  border: 1px solid #e2e7f4;
  background: #fff;
  color: #374151;
  font-size: 13.5px;
  cursor: pointer;
  transition: all 0.16s ease;
  box-shadow: var(--shadow-sm);
}

.example-chip .el-icon {
  color: var(--brand-primary);
  font-size: 14px;
}

.example-chip:hover {
  border-color: var(--brand-primary);
  color: var(--brand-primary);
  transform: translateY(-1px);
  box-shadow: 0 6px 16px rgba(79, 110, 247, 0.16);
}

.empty-hint {
  margin: 26px 0 0;
  font-size: 12px;
  color: var(--text-muted);
}

@media (max-width: 640px) {
  .empty-state {
    padding-top: 8px;
  }

  .empty-art {
    max-width: 290px;
  }

  .empty-title {
    font-size: 21px;
  }

  .empty-desc {
    font-size: 13.5px;
  }
}
</style>
