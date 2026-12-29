/**
 * Markdown 渲染：markdown-it + highlight.js 代码高亮 + DOMPurify 防 XSS
 */
import MarkdownIt from 'markdown-it'
import hljs from 'highlight.js'
import DOMPurify from 'dompurify'
import 'highlight.js/styles/github.css'

const md = new MarkdownIt({
  html: false, // 不解析原始 HTML，防止 XSS
  linkify: true,
  breaks: true,
  typographer: false,
  highlight(code, lang) {
    const language = (lang || '').trim().toLowerCase()
    if (language && hljs.getLanguage(language)) {
      try {
        return `<pre class="hljs"><code>${hljs.highlight(code, { language, ignoreIllegals: true }).value}</code></pre>`
      } catch {
        /* 降级为普通转义文本 */
      }
    }
    return `<pre class="hljs"><code>${md.utils.escapeHtml(code)}</code></pre>`
  },
})

// 所有链接在新窗口打开
const defaultLinkOpen =
  md.renderer.rules.link_open ||
  function (tokens, idx, options, env, self) {
    return self.renderToken(tokens, idx, options)
  }
md.renderer.rules.link_open = function (tokens, idx, options, env, self) {
  tokens[idx].attrSet('target', '_blank')
  tokens[idx].attrSet('rel', 'noopener noreferrer')
  return defaultLinkOpen(tokens, idx, options, env, self)
}

/**
 * 流式输出时，代码块可能只输出了开头的 ``` 还没闭合；
 * 这里临时补一个结束围栏，让代码块在流式输出过程中也能正常渲染。
 */
function closeUnfinishedFence(text) {
  const fenceLines = text.match(/^[ \t]*(?:```|~~~)/gm)
  if (fenceLines && fenceLines.length % 2 === 1) {
    return `${text}\n`
  }
  return text
}

/**
 * 把 Markdown 文本渲染为安全的 HTML
 * @param {string} content
 * @returns {string} 可直接用于 v-html
 */
export function renderMarkdown(content) {
  if (!content) return ''
  const html = md.render(closeUnfinishedFence(String(content)))
  return DOMPurify.sanitize(html, { ADD_ATTR: ['target'] })
}
