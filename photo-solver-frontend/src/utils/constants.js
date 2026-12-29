/** 只上传图片不输入文字时，默认发送的指令 */
export const DEFAULT_IMAGE_PROMPT = '请识别图片中的题目并给出详细解析'

/** 自定义工具 / 联网搜索名称 -> 中文展示名 */
export const TOOL_LABELS = {
  web_search: '联网搜索',
  add_favorite: '加入收藏',
  list_favorites: '查看收藏列表',
}

/** 推理阶段 stage -> 中文展示名（当 status 事件没有带 message 时兜底） */
export const STATUS_STAGE_LABELS = {
  recognizing: '正在识别题目内容',
  searching: '正在联网搜索解题方法',
  solving: '正在整理解题思路',
  favorite: '正在处理收藏',
  answering: '正在生成解析',
}

/** 空状态里的示例提问 */
export const EXAMPLE_PROMPTS = [
  { icon: 'EditPen', text: '解方程 x² − 5x + 6 = 0' },
  { icon: 'List', text: '查看我的收藏列表' },
  { icon: 'Star', text: '把刚才这道题加入收藏' },
  { icon: 'Search', text: '介绍一下韦达定理' },
]

/** 输入框上方的快捷指令 */
export const QUICK_PROMPTS = [
  { label: '把刚才这道题加入收藏', text: '帮我把刚才这道题加入到我的收藏' },
  { label: '查看我的收藏列表', text: '查看我的收藏列表' },
  { label: '联网搜索这类题的解题方法', text: '请联网搜索一下这类题的解题方法和相关知识点' },
]

/** 图片上传限制 */
export const IMAGE_MAX_SIZE = 10 * 1024 * 1024
export const IMAGE_ACCEPT = 'image/png,image/jpeg,image/webp,image/gif,image/bmp'
