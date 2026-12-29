/**
 * 通用格式化、文件校验、剪贴板工具
 */
import { IMAGE_ACCEPT, IMAGE_MAX_SIZE } from './constants'

/** 解析时间字符串（兼容 "YYYY-MM-DD HH:mm:ss" 这类 Safari 不支持的格式） */
export function parseDate(value) {
  if (!value) return null
  if (value instanceof Date) return Number.isNaN(value.getTime()) ? null : value
  let text = String(value).trim()
  if (/^\d{4}-\d{2}-\d{2} \d{2}:\d{2}/.test(text)) {
    text = text.replace(' ', 'T')
  }
  const date = new Date(text)
  return Number.isNaN(date.getTime()) ? null : date
}

const pad = (n) => String(n).padStart(2, '0')

/** 完整时间：YYYY-MM-DD HH:mm */
export function formatDateTime(value) {
  const date = parseDate(value)
  if (!date) return ''
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(date.getHours())}:${pad(date.getMinutes())}`
}

/** 消息时间：今天显示 HH:mm，今年显示 MM-DD HH:mm，其他显示完整日期 */
export function formatTime(value) {
  const date = parseDate(value)
  if (!date) return ''
  const now = new Date()
  const hhmm = `${pad(date.getHours())}:${pad(date.getMinutes())}`
  const sameDay =
    date.getFullYear() === now.getFullYear() &&
    date.getMonth() === now.getMonth() &&
    date.getDate() === now.getDate()
  if (sameDay) return hhmm
  if (date.getFullYear() === now.getFullYear()) {
    return `${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${hhmm}`
  }
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${hhmm}`
}

/** 相对时间（会话列表用）：刚刚 / x 分钟前 / HH:mm / 昨天 HH:mm / M月D日 */
export function formatRelativeTime(value) {
  const date = parseDate(value)
  if (!date) return ''
  const now = new Date()
  const diff = now.getTime() - date.getTime()
  const minute = 60 * 1000
  const hour = 60 * minute

  if (diff >= 0 && diff < minute) return '刚刚'
  if (diff >= minute && diff < hour) return `${Math.floor(diff / minute)} 分钟前`

  const hhmm = `${pad(date.getHours())}:${pad(date.getMinutes())}`
  const sameDay =
    date.getFullYear() === now.getFullYear() &&
    date.getMonth() === now.getMonth() &&
    date.getDate() === now.getDate()
  if (sameDay) return hhmm

  const yesterday = new Date(now.getFullYear(), now.getMonth(), now.getDate() - 1)
  const isYesterday =
    date.getFullYear() === yesterday.getFullYear() &&
    date.getMonth() === yesterday.getMonth() &&
    date.getDate() === yesterday.getDate()
  if (isYesterday) return `昨天 ${hhmm}`

  if (date.getFullYear() === now.getFullYear()) {
    return `${date.getMonth() + 1}月${date.getDate()}日`
  }
  return `${date.getFullYear()}年${date.getMonth() + 1}月${date.getDate()}日`
}

/** 文件大小格式化 */
export function formatFileSize(bytes) {
  if (!Number.isFinite(bytes)) return ''
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`
}

/**
 * 校验题目图片文件
 * @returns {string} 空字符串表示合法，否则返回错误提示
 */
export function validateImageFile(file) {
  if (!file) return '未选择文件'
  const typeOk = IMAGE_ACCEPT.split(',').includes(file.type) || /\.(jpe?g|png|webp|gif|bmp)$/i.test(file.name || '')
  if (!typeOk) return '仅支持 JPG / PNG / WebP / GIF / BMP 格式的图片'
  if (file.size > IMAGE_MAX_SIZE) return `图片不能超过 ${IMAGE_MAX_SIZE / 1024 / 1024}MB`
  return ''
}

/** 取 URL 的 host（用于搜索结果展示） */
export function getHost(url) {
  try {
    return new URL(url).host.replace(/^www\./, '')
  } catch {
    return ''
  }
}

/** 复制文本到剪贴板 */
export async function copyText(text) {
  if (navigator.clipboard && window.isSecureContext) {
    await navigator.clipboard.writeText(text)
    return true
  }
  const textarea = document.createElement('textarea')
  textarea.value = text
  textarea.style.position = 'fixed'
  textarea.style.opacity = '0'
  document.body.appendChild(textarea)
  textarea.select()
  try {
    document.execCommand('copy')
    return true
  } finally {
    document.body.removeChild(textarea)
  }
}
