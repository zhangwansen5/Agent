/**
 * 对话相关接口：OSS 直传上传图片 + 历史消息 + SSE 流式解题
 *
 * 接口风格与课堂「AI 私厨」骨架保持一致：
 * - GET  /api/v1/oss/presign?filename=  → 拿预签名上传地址，前端直传阿里云 OSS
 * - GET  /api/v1/chat/messages?thread_id=  → 按 thread_id 拉取历史消息
 * - DELETE /api/v1/chat/messages?thread_id= → 清空该 thread_id 的历史消息
 * - POST /api/v1/chat/stream  → 流式对话（纯文本 chunk 流，兼容标准 SSE 事件）
 */
import axios from 'axios'
import http, { API_BASE_URL, getErrorMessage, notifyUnauthorized } from './http'
import { consumeSSE } from '@/utils/sse'
import { getToken } from '@/utils/auth-storage'

/**
 * 上传题目图片（两步）：
 * 1. GET /api/v1/oss/presign?filename=xxx  → { uploadUrl, contentType, accessUrl }
 * 2. PUT 直传文件到 OSS 的 uploadUrl（注意 Content-Type 必须与签名时一致）
 *
 * @param {File} file
 * @returns {Promise<{url: string}>} 可公开访问的图片地址（accessUrl）
 */
export async function uploadImage(file) {
  // 给文件名加唯一前缀，避免不同用户上传同名文件互相覆盖
  const ext = (file.name || '').split('.').pop()?.toLowerCase() || 'png'
  const filename = `photo-solver/${Date.now()}-${Math.random().toString(36).slice(2, 8)}.${ext}`

  const presign = await http.get('/oss/presign', { params: { filename }, timeout: 30000 })
  const uploadUrl = presign?.uploadUrl
  const accessUrl = presign?.accessUrl
  const contentType = presign?.contentType || 'application/octet-stream'
  if (!uploadUrl || !accessUrl) throw new Error('预签名接口未返回 uploadUrl / accessUrl')

  // 直传 OSS：用独立的 axios 请求（不走 http 实例，避免带上多余的 Authorization 头）
  await axios.put(uploadUrl, file, {
    headers: { 'Content-Type': contentType },
    timeout: 120000,
  })

  return { url: accessUrl }
}

/**
 * 获取历史消息：GET /api/v1/chat/messages?thread_id=
 * 后端可实现为 LangChain checkpointer 的消息列表，前端兼容多种条目格式：
 * {role:'user'|'assistant'} 或 {type:'human'|'ai'}，content 为字符串或多模态数组
 */
export const getChatMessages = (threadId) =>
  http.get('/chat/messages', { params: { thread_id: threadId } })

/** 清空历史消息：DELETE /api/v1/chat/messages?thread_id= */
export const clearChatMessages = (threadId) =>
  http.delete('/chat/messages', { params: { thread_id: threadId } })

/** 从非 SSE 的错误响应里尽量提取 detail 字段 */
async function readErrorDetail(response) {
  try {
    const text = await response.text()
    const data = JSON.parse(text)
    if (typeof data?.detail === 'string') return data.detail
    if (typeof data?.message === 'string') return data.message
    if (data?.detail) return JSON.stringify(data.detail)
  } catch {
    /* ignore */
  }
  return ''
}

/**
 * 流式解题
 *
 * POST /api/v1/chat/stream
 * 请求体：{ message, image_url, thread_id }（与 AI 私厨的 ChatRequest 一致）
 *
 * 后端两种输出风格都能解析（src/utils/sse.js 自动检测）：
 * - 标准 SSE：event: session/status/tool/token/done/error + data: JSON
 * - 纯文本 chunk 流（AI 私厨）：直接 yield chunk.content，无 event/data 包装
 *
 * 由于要携带 Authorization 请求头，这里用 fetch + ReadableStream 解析流，
 * 而不是浏览器原生的 EventSource（EventSource 只支持 GET 且不能带请求头）。
 *
 * @param {{message: string, image_url: string|null, thread_id: string}} payload
 * @param {{
 *   onSession?: (data: any) => void,
 *   onStatus?: (data: any) => void,
 *   onTool?: (data: any) => void,
 *   onToken?: (data: any) => void,
 *   onDone?: (data: any) => void,
 *   onError?: (data: any) => void,
 * }} handlers
 * @param {AbortSignal} [signal] 用于"停止生成"
 */
export async function streamChat(payload, handlers = {}, signal) {
  const token = getToken()
  let response
  try {
    response = await fetch(`${API_BASE_URL}/chat/stream`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Accept: 'text/event-stream',
        // 兼容只看请求头识别会话的后端（无 JWT 时附带 thread_id 头）
        ...(token
          ? { Authorization: `Bearer ${token}` }
          : { 'x-thread-id': String(payload.thread_id || '') }),
      },
      body: JSON.stringify(payload),
      signal,
    })
  } catch (error) {
    if (error?.name === 'AbortError') throw error
    throw new Error(getErrorMessage(error, '无法连接后端服务，请确认后端已启动'))
  }

  if (!response.ok) {
    const detail = await readErrorDetail(response)
    const error = new Error(detail || `请求失败（HTTP ${response.status}）`)
    error.status = response.status
    if (response.status === 401) notifyUnauthorized()
    throw error
  }

  // 流式响应应为 text/event-stream 或纯文本流（text/plain）。
  // 如果后端返回 JSON（例如普通的 JSONResponse 或报错），视为接口格式不对。
  const contentType = response.headers.get('content-type') || ''
  if (contentType.includes('application/json')) {
    const detail = await readErrorDetail(response)
    throw new Error(
      detail ||
        '后端返回的是 JSON 而不是流式响应：请检查 /api/v1/chat/stream 是否返回 StreamingResponse(..., media_type="text/event-stream")',
    )
  }

  let streamError = null
  let doneSeen = false
  let errorSeen = false
  let receivedContent = false
  let rawMode = false

  await consumeSSE(response, (event, data) => {
    switch (event) {
      case 'session':
        handlers.onSession?.(data)
        break
      case 'status':
        handlers.onStatus?.(data)
        break
      case 'tool':
        handlers.onTool?.(data)
        break
      case 'token':
        receivedContent = true
        handlers.onToken?.(data)
        break
      case 'raw':
        // AI 私厨风格：后端直接 yield 纯文本片段（没有 event: / data: 包装）
        rawMode = true
        if (typeof data === 'string' && data) {
          receivedContent = true
          handlers.onToken?.(data)
        }
        break
      case 'done':
        doneSeen = true
        handlers.onDone?.(data)
        break
      case 'error': {
        errorSeen = true
        const message = typeof data === 'string' ? data : data?.detail || '解题过程中发生错误'
        streamError = new Error(message)
        handlers.onError?.(data)
        break
      }
      default:
        // 标准 SSE 中未写 event 字段的事件（event = 'message'）：
        // data 若是纯文本或 {"content": "..."} 也当作 token 处理
        if (event === 'message') {
          if (typeof data === 'string') {
            receivedContent = true
            handlers.onToken?.({ content: data })
          } else if (data && typeof data.content === 'string') {
            receivedContent = true
            handlers.onToken?.(data)
          }
        }
        break
    }
  })

  // 兼容没有发送 done 事件的流（AI 私厨风格后端在流正常结束时不会发 done）：
  // 只要收到了内容且没有 error，就视为正常完成，触发 onDone 收尾
  if (!doneSeen && !errorSeen && (rawMode || receivedContent)) {
    handlers.onDone?.({ implicit: true })
  }

  return { streamError }
}
