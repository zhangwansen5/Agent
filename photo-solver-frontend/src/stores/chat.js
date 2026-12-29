import { defineStore } from 'pinia'
import { ElMessage } from 'element-plus'
import { uploadImage, streamChat, getChatMessages, clearChatMessages } from '@/api/chat'
import { getErrorMessage } from '@/api/http'
import { DEFAULT_IMAGE_PROMPT, TOOL_LABELS } from '@/utils/constants'

/**
 * 生成一个随机的 thread_id（AI 私厨风格：Agent 靠它维护会话记忆）
 * 浏览器不支持 crypto.randomUUID 时降级为时间戳 + 随机数
 */
function createThreadId() {
  try {
    if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
      return crypto.randomUUID()
    }
  } catch {
    /* ignore */
  }
  return `thread-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`
}

const THREAD_ID_KEY = 'photo-solver:thread-id'

/** 从 localStorage 恢复 thread_id（可选：让同一浏览器刷新后延续同一对话的记忆） */
function loadThreadId() {
  try {
    const saved = localStorage.getItem(THREAD_ID_KEY)
    if (saved && typeof saved === 'string') return saved
  } catch {
    /* ignore */
  }
  return createThreadId()
}

function saveThreadId(id) {
  try {
    localStorage.setItem(THREAD_ID_KEY, id)
  } catch {
    /* ignore */
  }
}

/** 兼容后端直接返回数组，或返回 { items: [] } / { messages: [] } */
function extractList(data, ...keys) {
  if (Array.isArray(data)) return data
  for (const key of keys) {
    if (Array.isArray(data?.[key])) return data[key]
  }
  if (Array.isArray(data?.items)) return data.items
  if (Array.isArray(data?.data)) return data.data
  return []
}

/** 把后端返回的消息条目格式化成前端消息结构（兼容多种 checkpointer 输出） */
function normalizeMessage(msg) {
  // 兼容 role: 'user'|'assistant' 与 type: 'human'|'ai' 两种角色标记
  const rawRole = msg?.role || msg?.type
  const role =
    rawRole === 'user' || rawRole === 'human' ? 'user' : 'assistant'
  // 兼容纯字符串 content，以及数组形式的多模态 content（如 [{type:'text',text:'...'}]）
  let content =
    typeof msg?.content === 'string'
      ? msg.content
      : Array.isArray(msg?.content)
        ? msg.content
            .map((part) => (typeof part === 'string' ? part : part?.text || ''))
            .join('')
        : ''
  // 兼容部分 checkpointer 输出把消息包在 {message: {...}} 里
  if (!content && msg?.message) {
    const inner = msg.message
    if (typeof inner?.content === 'string') content = inner.content
    else if (Array.isArray(inner?.content))
      content = inner.content
        .map((part) => (typeof part === 'string' ? part : part?.text || ''))
        .join('')
  }
  return {
    id: msg?.id ?? `srv-${Math.random().toString(36).slice(2, 10)}`,
    role,
    content,
    image_url: msg?.image_url || null,
    created_at: msg?.created_at || null,
    streaming: false,
    status: null,
    tools: [],
    error: '',
    stopped: false,
  }
}

function normalizeTool(data) {
  const name = data?.name || 'tool'
  return {
    id: data?.id || `tool-${name}-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
    name,
    label: data?.label || TOOL_LABELS[name] || name,
    status: ['running', 'done', 'error'].includes(data?.status) ? data.status : 'running',
    arguments: data?.arguments ?? null,
    result: data?.result ?? null,
    results: Array.isArray(data?.results) ? data.results : null,
    error: data?.error || null,
  }
}

/**
 * 对话状态：单一 thread_id（AI 私厨风格）+ 消息列表 + SSE 流式解题
 *
 * 与多会话版的区别：
 * - 没有 sessions 表和会话列表，Agent 的记忆完全由后端 checkpointer 按 thread_id 维护；
 * - 「新建对话」= 后端清空该 thread_id 的历史 + 前端换一个新 thread_id；
 * - 刷新页面时用保存的 thread_id 拉一次 GET /chat/messages 恢复历史。
 */
export const useChatStore = defineStore('chat', {
  state: () => ({
    /** 当前对话的 thread_id（随每个请求发送，后端以此定位对话记忆） */
    threadId: loadThreadId(),
    messages: [],
    messagesLoading: false,

    sending: false, // 整次发送流程（上传 + 流式）进行中
    uploading: false, // 正在上传图片
    streaming: false, // SSE 流进行中

    abortController: null,
    streamSeq: 0, // 用于丢弃已失效的流回调
  }),

  actions: {
    /** 进入页面时加载当前 thread_id 的历史消息：GET /api/v1/chat/messages */
    async loadHistory() {
      const threadId = this.threadId
      this.messagesLoading = true
      try {
        const data = await getChatMessages(threadId)
        const list = extractList(data, 'messages', 'items')
        if (this.threadId !== threadId) return // 期间切换了对话，丢弃
        this.messages = list.map(normalizeMessage)
      } catch (error) {
        // 历史加载失败不阻塞聊天（后端未实现该接口时静默降级为新对话）
        if (error?.response?.status === 404 || error?.response?.status === 405) {
          this.messages = []
        } else {
          ElMessage.error(getErrorMessage(error, '加载历史消息失败'))
        }
      } finally {
        if (this.threadId === threadId) this.messagesLoading = false
      }
    },

    /** 开始一个新对话：清空后端历史 + 换新的 thread_id */
    async newChat() {
      if (this.sending || this.streaming) this.stopStreaming()
      this.streamSeq += 1

      // 先尝试清空后端该 thread_id 的历史（失败不阻塞，静默丢弃）
      const oldThreadId = this.threadId
      try {
        await clearChatMessages(oldThreadId)
      } catch {
        /* 后端未实现清空接口也可以继续：旧记忆随 thread_id 废弃 */
      }

      this.threadId = createThreadId()
      saveThreadId(this.threadId)
      this.messages = []
      this.messagesLoading = false
      this.sending = false
      this.streaming = false
      this.uploading = false
      this.abortController = null
    },

    /** 停止生成 */
    stopStreaming() {
      if (this.abortController) {
        this.abortController.abort()
      }
    },

    /**
     * 发送一条消息并接收流式解析
     * @param {{ text?: string, file?: File|null }} payload
     */
    async send({ text = '', file = null } = {}) {
      if (this.sending || this.streaming) return false

      const rawText = String(text || '').trim()
      if (!rawText && !file) return false
      const finalText = rawText || DEFAULT_IMAGE_PROMPT

      this.sending = true

      // ---------- 1. 有图片先上传（OSS 预签名 + 直传），拿到可访问的 url ----------
      let imageUrl = null
      if (file) {
        this.uploading = true
        try {
          const res = await uploadImage(file)
          imageUrl = res?.url || res?.accessUrl || res?.image_url || null
          if (!imageUrl) throw new Error('图片上传接口未返回 url 字段')
        } catch (error) {
          this.uploading = false
          this.sending = false
          ElMessage.error(getErrorMessage(error, '图片上传失败，请稍后重试'))
          return false
        }
        this.uploading = false
      }

      // ---------- 2. 先插入用户消息与"流式占位"的助手消息 ----------
      const now = new Date().toISOString()
      const assistantId = `local-assistant-${Date.now()}`
      this.messages.push(
        {
          id: `local-user-${Date.now()}`,
          role: 'user',
          content: finalText,
          image_url: imageUrl,
          created_at: now,
          streaming: false,
          status: null,
          tools: [],
          error: '',
          stopped: false,
        },
        {
          id: assistantId,
          role: 'assistant',
          content: '',
          image_url: null,
          created_at: now,
          streaming: true,
          status: null,
          tools: [],
          error: '',
          stopped: false,
        },
      )

      // ---------- 3. 发起流式请求 ----------
      const controller = new AbortController()
      const streamId = ++this.streamSeq
      this.abortController = controller
      this.streaming = true

      const isCurrent = () => this.streamSeq === streamId
      const patchAssistant = (fn) => {
        if (!isCurrent()) return
        const target = this.messages.find((m) => m.id === assistantId)
        if (target) fn(target)
      }

      try {
        const { streamError } = await streamChat(
          {
            message: finalText,
            image_url: imageUrl,
            thread_id: this.threadId,
          },
          {
            // （标准 SSE 才有）后端确认了会话
            onSession: () => {},
            // 当前处理阶段（标准 SSE 才有）
            onStatus: (data) => {
              if (!data) return
              patchAssistant((a) => {
                a.status = {
                  stage: data.stage || '',
                  message: data.message || '',
                }
              })
            },
            // 工具调用（标准 SSE 才有：联网搜索 / 加入收藏 / 查看收藏列表）
            onTool: (data) => {
              const incoming = normalizeTool(data)
              patchAssistant((a) => {
                const index = a.tools.findIndex((t) => t.id === incoming.id)
                if (index >= 0) {
                  const prev = a.tools[index]
                  a.tools[index] = {
                    ...prev,
                    ...incoming,
                    label: incoming.label === incoming.name && prev.label ? prev.label : incoming.label,
                    results: incoming.results || prev.results,
                    arguments: incoming.arguments ?? prev.arguments,
                  }
                } else {
                  a.tools.push(incoming)
                }
              })
            },
            // 流式文本片段（Markdown）
            onToken: (data) => {
              const chunk = typeof data === 'string' ? data : data?.content
              if (typeof chunk !== 'string' || !chunk) return
              patchAssistant((a) => {
                a.content += chunk
              })
            },
            // 流正常结束
            onDone: () => {
              patchAssistant((a) => {
                a.streaming = false
                a.status = null
                a.tools.forEach((t) => {
                  if (t.status === 'running') t.status = 'done'
                })
              })
            },
            // 后端主动发送的 error 事件
            onError: (data) => {
              const detail =
                typeof data === 'string' ? data : data?.detail || data?.message || '解题过程中发生错误'
              patchAssistant((a) => {
                a.streaming = false
                a.status = null
                a.error = detail
              })
            },
          },
          controller.signal,
        )

        if (isCurrent()) {
          patchAssistant((a) => {
            if (a.streaming) {
              a.streaming = false
              a.status = null
              if (!a.content && !a.error) {
                a.error =
                  streamError?.message ||
                  '解题已结束，但未收到任何解析内容：请检查后端 /chat/stream 是否有输出'
              }
            }
          })
        }
      } catch (error) {
        if (isCurrent()) {
          if (error?.name === 'AbortError' || controller.signal.aborted) {
            // 用户主动点击"停止生成"
            patchAssistant((a) => {
              a.streaming = false
              a.status = null
              a.stopped = true
              a.tools.forEach((t) => {
                if (t.status === 'running') {
                  t.status = 'error'
                  t.error = t.error || '已停止'
                }
              })
            })
          } else {
            const message = getErrorMessage(error, '解题失败，请稍后重试')
            patchAssistant((a) => {
              a.streaming = false
              a.status = null
              a.error = message
            })
            if (error?.status !== 401) ElMessage.error(message)
          }
        }
      } finally {
        if (this.streamSeq === streamId) {
          this.streaming = false
          this.sending = false
          this.uploading = false
          this.abortController = null
        }
      }
      return true
    },
  },
})
