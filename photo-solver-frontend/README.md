# 拍照识题 Agent · 前端（Vue 3）

> 2601B 第二周周考技能试题「拍照识题 Agent」的**完整前端页面**。
> 前端所有页面、交互、SSE 流式输出与 Markdown 渲染已实现完毕，**后端接口由学生自行实现**（FastAPI + LangChain `create_agent`）。

---

## 一、功能清单

| 功能 | 页面 / 组件 | 说明 |
| --- | --- | --- |
| 用户 JWT 登录 / 注册 | `src/views/LoginView.vue` | 登录后 Token 存 `localStorage`，所有请求自动带 `Authorization: Bearer`；本地有 Token 时 401 自动退出并跳登录页 |
| 拍照 / 上传题目图片 | `src/components/ChatInput.vue`、`src/components/EmptyState.vue` | 点击相机图标选择图片（手机端可选拍照 / 相册）、拖拽、Ctrl+V 粘贴；支持 JPG / PNG / WebP / GIF / BMP，≤10MB |
| 文字题目输入 | `src/components/ChatInput.vue` | 多行输入框，Enter 发送、Shift+Enter 换行（兼容中文输入法） |
| 流式解题 + Markdown 渲染 | `src/api/chat.js`、`src/utils/sse.js`、`src/utils/markdown.js` | `fetch` + `ReadableStream` 消费纯文本流（自动识别，兼容帧式 SSE）；markdown-it + highlight.js + DOMPurify 实时渲染；可点击「停止」中断生成 |
| 推理过程可视化（可选能力） | `src/components/MessageItem.vue`、`src/components/ToolCallCard.vue` | 当前阶段提示（识别 / 联网搜索 / 生成解析）与工具卡片，**仅在标准 SSE 事件模式下显示**；本项目约定的纯文本流下后端不发送 `status`/`tool` 事件，前端只显示「正在思考…」占位与流式正文（见接口文档 7.2） |
| 结构化解题解析 | `src/components/MarkdownView.vue` | 标题、列表、表格、代码块高亮、引用等 |
| 自定义工具体现 | Agent 通过 `add_favorite` / `list_favorites` 工具完成 | 工具在后端直接读写数据库（结果看数据库 `favorites` 表；联网搜索看后端日志）；本周试题不要求收藏相关的后端接口，前端不提供收藏页 |
| 对话记忆 | `src/layouts/AppLayout.vue`、`src/views/ChatView.vue` | 单一对话（thread_id），刷新自动恢复历史、新建对话清空重来、导出 Markdown；记忆由后端 checkpointer / SQLite 维护 |
| 响应式布局 | 全部页面 | 手机 / 平板 / 桌面均可使用，移动端侧边栏抽屉式展开 |

---

## 二、技术栈

| 依赖 | 版本 | 用途 |
| --- | --- | --- |
| Vue | ^3.5 | 组合式 API（`<script setup>`） |
| Vite | ^8 | 开发服务器，含 `/api` SSE 代理 |
| Element Plus | ^2.14 | UI 组件库 |
| @element-plus/icons-vue | ^2.3 | 图标 |
| Pinia | ^3 | 状态管理（auth / chat） |
| Vue Router | ^4 | 路由（登录守卫代码已写好但默认注释，按需开启） |
| axios | ^1.23 | HTTP 请求（统一拦截器） |
| markdown-it | ^15 | Markdown 渲染 |
| highlight.js | ^11 | 代码块高亮 |
| dompurify | ^3.5 | 渲染结果 XSS 过滤 |

---

## 三、目录结构

```
photo-solver-frontend/
├── index.html
├── package.json
├── vite.config.js              # /api、/uploads、/static 代理到后端 localhost:8001
├── .env.example                # VITE_API_TARGET 可覆盖后端地址
├── docs/
│   ├── 使用文档.md              # 页面使用说明、启动方式、验收流程
│   └── 后端接口文档.md          # ★ 后端接口契约（所有接口、流式规则、登录上下文、实现要点、curl 自测）
└── src/
    ├── main.js                 # 引入 Element Plus / Pinia / Router / 全局图标
    ├── App.vue                 # 全局监听 401 过期事件
    ├── api/
    │   ├── http.js             # axios 实例、Token 注入、错误信息提取
    │   ├── auth.js             # 登录 / 注册 / 当前用户
    │   └── chat.js             # 图片上传 + SSE 流式对话（fetch）
    ├── layouts/
    │   └── AppLayout.vue       # 侧边栏（新建对话、导航、当前对话、用户信息）+ 顶栏
    ├── router/
    │   └── index.js            # /login、/chat、登录守卫（已注释可选）
    ├── stores/
    │   ├── auth.js             # 登录态、用户信息
    │   └── chat.js             # thread_id 生命周期、消息、发送流程、流式回调映射
    ├── views/
    │   ├── LoginView.vue       # 登录 / 注册
    │   └── ChatView.vue        # 拍照识题主界面
    ├── components/
    │   ├── BrandMark.vue       # Logo
    │   ├── EmptyState.vue      # 空状态（引导上传图片 / 快捷提问）
    │   ├── ChatInput.vue       # 输入框（图片选择 / 拖拽 / 粘贴 / 发送 / 停止 / 快捷指令）
    │   ├── MessageItem.vue     # 消息气泡（推理过程、Markdown、复制）
    │   ├── ToolCallCard.vue    # 工具调用卡片（联网搜索、加入收藏、查看收藏列表）
    │   └── MarkdownView.vue    # Markdown 渲染组件
    ├── utils/
    │   ├── sse.js              # 流解析器（fetch ReadableStream；纯文本流为主，兼容标准 SSE 帧）
    │   ├── markdown.js         # markdown-it + highlight.js + DOMPurify
    │   ├── format.js           # 时间格式化、文件校验、复制
    │   ├── constants.js        # 工具名称映射、阶段映射、默认提示语
    │   └── auth-storage.js     # Token / 用户信息 localStorage 存取
    └── styles/
        ├── global.css          # 全局变量、Element Plus 主题色
        └── markdown.css        # Markdown 排版样式
```

---

## 四、快速开始

### 4.1 环境要求

- Node.js ≥ 20.19（推荐 22 / 24）
- npm ≥ 10

### 4.2 安装依赖并启动

```bash
# 进入前端目录
cd photo-solver-frontend

# 安装依赖（如网络较慢，可使用 npm config set registry https://registry.npmmirror.com）
npm install

# 启动开发服务器（默认 http://localhost:5173，端口被占用会自动顺延到 5174…）
npm run dev
```

打开 `http://localhost:5173/login` 进入登录页（终端可能显示 `http://localhost:5173`；当前未启用路由守卫，访问根路径会直接进入 `/chat`，未登录时会因 401 报错，建议直接访问 `/login`）。

### 4.3 后端地址

前端默认通过 Vite 代理把 `/api`、`/uploads`、`/static` 转发到 **`http://localhost:8001`**（与课堂「AI 私厨」案例一致）。

如果后端端口不同，在项目根目录新建 `.env`：

```dotenv
VITE_API_TARGET=http://localhost:8002
```

修改后**重启** `npm run dev`。

> 说明：前端请求统一使用相对路径 `/api/v1/...`，经 Vite 代理转发到后端，不需要处理跨域。

---

## 五、后端开发指南

> **所有接口定义请看 [`docs/后端接口文档.md`](docs/后端接口文档.md)**，里面包含每个接口的请求/响应字段、示例、流式输出规则（纯文本流）、登录上下文注入、FastAPI 示例代码、curl 自测命令与验收点对照。

需要实现的接口一览（前缀 `/api/v1`，除注册登录外都需要 `Authorization: Bearer <token>`）：

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/auth/register` | 注册 |
| POST | `/auth/login` | 登录，返回 JWT（`access_token`、`token_type`、`user`） |
| GET | `/auth/me` | 当前用户 |
| GET | `/oss/presign?filename=` | **获取图片预签名**（浏览器随后直接 PUT 到 OSS） |
| GET | `/chat/messages?thread_id=` | 当前对话的历史消息 |
| DELETE | `/chat/messages?thread_id=` | 清空当前对话的历史消息 |
| POST | `/chat/stream` | **流式解题（核心）**：AI 私厨风格纯文本 chunk 流（`yield chunk.content`） |

> 收藏能力只通过两个 **Agent 工具**实现：`add_favorite`（加入收藏）和 `list_favorites`（查看收藏列表），不要求收藏相关的 REST 接口（见接口文档第 6 章）。

### 5.1 流式输出规则（AI 私厨风格）

`POST /api/v1/chat/stream` 的响应为**纯文本 chunk 流**——与课堂「AI 私厨」案例完全一致，生成器直接 `yield chunk.content`，**不需要** `event:`/`data:` 帧和任何 SSE 事件定义：

```python
async for chunk, metadata in agent.stream({"messages": [HumanMessage(content=user_content)]},
                                          config=agent_config, stream_mode="messages"):
    if isinstance(chunk, AIMessageChunk) and chunk.content:
        yield chunk.content          # 就这一行，完了

return StreamingResponse(generator(), media_type="text/event-stream")
```

```python
{
  "message": "解方程 x² − 5x + 6 = 0",
  "image_url": None,
  "thread_id": "5f1c2b8e-3a44-4d6e-9f11-8c2adbe34a90"
}
```

- 前端自动识别纯文本流并逐段渲染 Markdown（标题/列表/表格/代码高亮全部生效）；
- 流正常关闭即视为完成，无需发送 `done`；
- 联网搜索的调用过程**看后端日志**（`[web_search] query=...`），前端不展示；
- 出错时 `yield` 一句人话即可（例如 `"信息检索失败，试试看手动输入题目内容？"`，风格与私厨案例一致即可）。

字段细节、错误处理、停止生成、完整 FastAPI 参考见接口文档第 7 节。

---

## 六、页面与交互说明

### 6.1 登录页 `/login`

- 登录 / 注册可切换；注册成功后自动切回登录并填入用户名。
- 校验规则：用户名 3~20 位，密码 6~32 位，注册时需二次确认密码。
- 登录成功进入 `/chat`，若地址带 `?redirect=` 则跳回原页面；⚠️ 当前 `src/router/index.js` 的登录守卫默认被注释，**本地无 Token 时直接访问主页面不会主动重定向**，接口 401 也不会触发退出（`App.vue` 在无 Token 时直接返回），需手动访问 `/login`；只有本地 Token 失效（接口 401）时才会自动退出并回到登录页；如需主动跳转请取消 `router.beforeEach` 注释。
- 页面底部注明本次调用的接口：`POST /api/v1/auth/login`、`POST /api/v1/auth/register`。

### 6.2 拍照识题 `/chat`

- **空状态**：引导上传图片 / 拍照识别按钮、示例提问 chips（点击直接发送）。
- **输入区**：
  - 相机图标：选择图片（手机端会自动弹出拍照 / 相册选择），支持拖拽到输入区、`Ctrl/Cmd+V` 粘贴图片；
  - 选中后显示缩略图预览，可移除；
  - 仅图片无文字时会自动发送「请识别图片中的题目并给出详细解析」；
  - 上方快捷指令：「把刚才这道题加入收藏」「查看我的收藏列表」「联网搜索这类题的解题方法」；
  - 发送中按钮变为「停止」，点击调用 `AbortController.abort()` 中断流式请求。
- **消息区**：
  - 用户消息：图片 + 文字气泡（图片可点击放大预览）；
  - 助手消息：顶部「AI Agent」+ 推理过程面板 + Markdown 解析结果 + 错误/已停止提示 + 底部「复制解析」。纯文本流下推理过程面板只显示「正在思考…」占位，不显示阶段条与工具卡片。
  - 工具卡片（仅标准 SSE 事件模式）：`web_search` 展示参考链接；`list_favorites` 展示返回的文本；`add_favorite` 显示已加入收藏。
  - 流式输出时光标闪烁跟随；自动滚动到底部（用户手动上滑时不打扰）。
- **对话记忆**：单一对话模式（AI 私厨风格），前端持有 `thread_id`，刷新时从 `GET /chat/messages?thread_id=` 恢复历史；「新建对话」调用 `DELETE /chat/messages` 后切换新 `thread_id`。

### 6.3 收藏（Agent 工具）

- 本周试题不要求收藏相关的后端接口，前端不提供「我的收藏」页面。
- 收藏能力只通过 Agent 工具 `add_favorite` / `list_favorites` 实现，在对话中用自然语言触发。

---

## 七、联调步骤（给后端的同学）

1. 先按接口文档把 **注册 / 登录 / `/auth/me`** 做好（注意：试题要求必须新建项目，可拷贝 `app/` 骨架示例代码），用接口文档第 10 节的 curl 命令自测通过。
2. 启动后端（`uvicorn app.main:app --port 8001`）和前端（`npm run dev`），浏览器打开前端（`http://localhost:5173/login`），注册并登录。
3. 实现 `/oss/presign`、`/chat/messages`，然后实现核心的 `/chat/stream`（骨架已有路由占位，补全即可；先用假数据验证前端渲染，再接入真实 Agent）；收藏能力用两个 Agent 工具 `add_favorite` / `list_favorites` 实现，不要求收藏 REST 接口。
4. 用 `curl -N` 检查 `/chat/stream` 的原始输出：应为**连续的纯文本片段**（`yield chunk.content`），不是 JSON、不是 `event:`/`data:` 帧。
5. 按验收标准逐条走一遍：登录 → 上传图片识题 → 联网搜索 → 对话内加入收藏 → 查看收藏列表 → 刷新页面验证历史。

---

## 八、常见问题

- **端口 5173 被占用**：Vite 会自动尝试 5174、5175…，以终端输出的 Local 地址为准；也可以 `npm run dev -- --port 5180`。
- **接口提示「无法连接后端服务」**：确认后端已启动且端口与 `vite.config.js` 中的 `VITE_API_TARGET` 一致；检查 `.env` 修改后是否重启了 `npm run dev`。
- **流式输出变成一次性出现**：后端流式响应被缓冲了，检查 `StreamingResponse(media_type="text/event-stream")`、响应头 `X-Accel-Buffering: no`。
- **前端报「后端返回的是 JSON 而不是流式响应」**：说明 `/chat/stream` 返回了 `application/json` 响应，检查是否返回 `StreamingResponse(..., media_type="text/event-stream")`。
- **修改了 `.env` 或 `vite.config.js` 不生效**：Vite 不会热加载这些配置，需要重启 `npm run dev`。

更完整的排错表见接口文档第 11 节。
