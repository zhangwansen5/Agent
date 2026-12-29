/**
 * axios 实例与统一错误处理
 */
import axios from 'axios'
import { getToken } from '@/utils/auth-storage'

/** 后端接口前缀，默认 /api/v1（开发环境由 Vite 代理到 http://localhost:8001） */
export const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || '/api/v1').replace(/\/+$/, '')

/** 认证类接口返回 401 时不触发“登录过期”跳转 */
const AUTH_FREE_URLS = ['/auth/login', '/auth/register']

/** 通知全局：登录已过期（App.vue 监听该事件后退出并跳转登录页） */
export function notifyUnauthorized() {
  window.dispatchEvent(new CustomEvent('auth:expired'))
}

/**
 * 从 axios error / fetch error 中提取对用户友好的错误提示
 */
export function getErrorMessage(error, fallback = '请求失败，请稍后重试') {
  if (!error) return fallback

  const data = error.response?.data ?? error.data
  const detail = data?.detail ?? data?.message ?? data?.error

  if (typeof detail === 'string' && detail.trim()) return detail
  if (Array.isArray(detail) && detail.length) {
    // FastAPI 422 参数校验错误格式：[{ loc: ['body', 'username'], msg: '...' }]
    return detail
      .map((item) => {
        if (typeof item === 'string') return item
        const field = Array.isArray(item?.loc) ? item.loc.filter((p) => p !== 'body').join('.') : ''
        return field ? `${field}: ${item?.msg || '参数不合法'}` : item?.msg || '参数不合法'
      })
      .join('；')
  }

  if (error.code === 'ECONNABORTED') return '请求超时，请检查后端服务是否正常'
  if (error.message === 'Network Error') {
    return '无法连接后端服务，请确认后端已启动（默认 http://localhost:8001）'
  }
  if (typeof error.message === 'string' && error.message.startsWith('Failed to fetch')) {
    return '无法连接后端服务，请确认后端已启动（默认 http://localhost:8001）'
  }
  return error.message || fallback
}

const http = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
})

// 请求拦截：自动携带 JWT
http.interceptors.request.use((config) => {
  const token = getToken()
  if (token) {
    config.headers = config.headers || {}
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// 响应拦截：直接返回 data；401 统一提示登录过期
http.interceptors.response.use(
  (response) => response.data,
  (error) => {
    const status = error.response?.status
    const url = error.config?.url || ''
    if (status === 401 && !AUTH_FREE_URLS.some((path) => url.includes(path))) {
      notifyUnauthorized()
    }
    return Promise.reject(error)
  },
)

export default http
