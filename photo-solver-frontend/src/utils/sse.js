/**
 * SSE（Server-Sent Events）解析工具
 *
 * 同时兼容两种后端流式输出风格：
 *
 * ① 本项目约定的「结构化 SSE 事件」（推荐，功能最完整）：
 *    event: status
 *    data: {"stage": "recognizing", "message": "正在识别题干"}
 *
 *    event: tool
 *    data: {"id": "call_1", "name": "web_search", "status": "running", "arguments": {"query": "..."}}
 *
 *    event: token
 *    data: {"content": "## 题目解析\n"}
 *
 *    event: done
 *    data: {"session_id": 1, "message_id": 2}
 *
 * ② 课堂「AI 私厨」风格：后端直接 yield 纯文本片段（没有 event: / data: 包装），例如：
 *    StreamingResponse(search_recipes(...), media_type="text/event-stream")
 *    其中 search_recipes 里 `yield chunk.content`（纯 Markdown 文本）
 *
 * 解析器会在收到流的第一段数据时自动判断属于哪一种：
 *  - 以 `event:` / `data:` / `id:` / `retry:` / `:`（注释心跳）开头 → 按标准 SSE 逐事件解析，
 *    回调 onEvent(eventName, data)；
 *  - 其它内容 → 视为纯文本流，每收到一段就立即回调 onEvent('raw', 文本片段)，
 *    由上层当作流式 token 直接渲染，不做缓冲。
 */

/** 把字符串解析为 JSON；解析失败则原样返回字符串 */
function parseData(raw) {
  const text = raw.trim()
  if (!text) return null
  try {
    return JSON.parse(text)
  } catch {
    return text
  }
}

const SSE_FIELD_RE = /^(event|data|id|retry)\s*:/
const SSE_FIELD_PARTIAL_RE = /^(event|data|id|retry)\s*$/

/**
 * 判断流的类型
 * @param {string} text 去掉开头空白后的已缓冲文本
 * @returns {'sse' | 'raw' | 'wait'} wait 表示当前数据太少，还无法判断
 */
function detectStreamMode(text) {
  if (!text) return 'wait'
  if (text.startsWith(':')) return 'sse' // 注释心跳开头
  const newlineIndex = text.indexOf('\n')
  const firstLine = newlineIndex === -1 ? text : text.slice(0, newlineIndex)
  if (SSE_FIELD_RE.test(firstLine)) return 'sse'
  // 例如目前只收到 "eve"、"data" 这几个字符，再多等一点数据即可判断
  if (newlineIndex === -1 && SSE_FIELD_PARTIAL_RE.test(firstLine)) return 'wait'
  return 'raw'
}

/**
 * 读取 fetch 响应流并按事件回调
 * @param {Response} response fetch 返回的响应（text/event-stream 或纯文本流）
 * @param {(event: string, data: any, rawData: string) => void} onEvent
 *        - 标准 SSE：event 为事件名（如 session / status / tool / token / done / error，未指定 event 时为 'message'）
 *        - 纯文本流：event 为 'raw'，data 为文本片段
 */
export async function consumeSSE(response, onEvent) {
  if (!response.body) throw new Error('当前浏览器不支持流式响应（response.body 为空）')

  const reader = response.body.getReader()
  const decoder = new TextDecoder('utf-8')

  /** 'detect' 尚未判断 | 'sse' 标准 SSE 事件流 | 'raw' 纯文本流 */
  let mode = 'detect'
  let buffer = ''
  let eventName = ''
  let dataLines = []

  const dispatch = () => {
    if (dataLines.length === 0) {
      eventName = ''
      return
    }
    const rawData = dataLines.join('\n')
    const event = eventName || 'message'
    eventName = ''
    dataLines = []
    // 兼容部分后端用 data: [DONE] 作为结束标记的写法
    if (rawData.trim() === '[DONE]') return
    onEvent(event, parseData(rawData), rawData)
  }

  /**
   * 逐行处理（支持 \r\n 与 \n）
   * 既识别标准的 "event: xxx" 写法（冒号后有空格），也兼容 "event:xxx" 的写法
   */
  const processLine = (rawLine) => {
    const line = rawLine.endsWith('\r') ? rawLine.slice(0, -1) : rawLine
    if (line === '') {
      // 空行：分派一个事件
      dispatch()
      return
    }
    if (line.startsWith(':')) return // 注释/心跳行，忽略

    const colonIndex = line.indexOf(':')
    const field = colonIndex === -1 ? line : line.slice(0, colonIndex)
    let value = colonIndex === -1 ? '' : line.slice(colonIndex + 1)
    if (value.startsWith(' ')) value = value.slice(1)

    if (field === 'event') eventName = value
    else if (field === 'data') dataLines.push(value)
    // id / retry 字段本项目不需要，忽略
  }

  /** 纯文本流：立即把文本片段交出去（不缓冲、不攒行） */
  const emitRaw = (text) => {
    if (text) onEvent('raw', text, text)
  }

  try {
    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      const text = decoder.decode(value, { stream: true })
      if (!text) continue

      // 已确认是纯文本流：来一段就发一段
      if (mode === 'raw') {
        emitRaw(text)
        continue
      }

      buffer += text

      // 尚未确认流类型：先判断
      if (mode === 'detect') {
        const trimmed = buffer.replace(/^[\s\uFEFF]+/, '')
        const verdict = detectStreamMode(trimmed)
        if (verdict === 'wait') continue
        mode = verdict
        if (mode === 'raw') {
          // 把已经缓冲的内容整段交出去，之后走 raw 逻辑
          const pending = buffer
          buffer = ''
          emitRaw(pending)
          continue
        }
      }

      // 标准 SSE：按行解析
      let newlineIndex
      while ((newlineIndex = buffer.indexOf('\n')) !== -1) {
        const line = buffer.slice(0, newlineIndex)
        buffer = buffer.slice(newlineIndex + 1)
        processLine(line)
      }
    }

    // ---------- 流结束：处理残留数据 ----------
    const tail = decoder.decode()
    if (mode === 'raw') {
      emitRaw(tail)
    } else if (mode === 'detect') {
      // 整个流非常短，还没判断出类型就结束了
      const pending = buffer + tail
      if (pending.trim()) emitRaw(pending)
    } else {
      buffer += tail
      if (buffer) {
        for (const line of buffer.split('\n')) processLine(line)
      }
      // 如果最后一个事件后没有空行，也要分派出去
      dispatch()
    }
  } catch (error) {
    if (error?.name === 'AbortError') throw error
    throw new Error(`读取流式响应失败：${error?.message || error}`)
  } finally {
    try {
      reader.releaseLock()
    } catch {
      /* ignore */
    }
  }
}
