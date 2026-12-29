import asyncio
import base64
import logging
import mimetypes
import os
import json
import re
from collections.abc import AsyncIterator
from urllib.parse import unquote

from sqlalchemy.orm import Session

from app import config
from app.config import UPLOAD_DIR
from app.models import Favorite, Message, SessionLocal

logger = logging.getLogger("photo-solver")

SYSTEM_PROMPT = """你是一个中文「拍照识题 Agent」，负责识别题目并给出结构化的解题解析。

工作流程：
1. 识别用户输入的文字题目或图片中的题干内容，先复述识别到的题目。
2. 在给出解析前，先调用 `web_search` 工具联网检索这类题目的解题方法或相关知识点（query 用简洁的题目关键词）。
3. 参考检索结果，输出结构化 Markdown 解析，建议包含以下小节：
   ## 题目识别
   ## 解题思路
   ## 详细步骤
   ## 最终答案
   ## 知识点总结
4. 收藏相关操作必须调用工具完成，不要自己编造结果：
   - 用户说「把刚才这道题加入收藏」→ 调用 `add_favorite`（可不传参数，工具会自动收藏本会话最近一道题）。
   - 用户说「查看我的收藏列表」→ 调用 `list_favorites`。
   - 用户说「删除第 N 个收藏」→ 调用 `delete_favorite(favorite_id=N)`。
   - 用户说「清空收藏」→ 调用 `clear_favorites`。
5. 所有输出使用简体中文，使用 Markdown 排版，不要输出工具调用的 JSON。"""


# =====================================================================
# 联网搜索工具（必应搜索，无需 API Key；失败时降级返回提示）
# =====================================================================
def _bing_search(query: str, max_results: int = 5) -> list[dict]:
    import requests
    from bs4 import BeautifulSoup

    resp = requests.get(
        "https://cn.bing.com/search",
        params={"q": query},
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
            ),
            "Accept-Language": "zh-CN,zh;q=0.9",
        },
        timeout=10,
    )
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    results: list[dict] = []
    for li in soup.select("li.b_algo")[:max_results]:
        link = li.select_one("h2 a")
        if not link:
            continue
        title = link.get_text(" ", strip=True)
        url = link.get("href") or ""
        snippet_el = li.select_one(".b_caption p") or li.select_one("p")
        snippet = snippet_el.get_text(" ", strip=True) if snippet_el else ""
        if title and url:
            results.append({"title": title, "url": url, "snippet": snippet})
    return results


def run_web_search(query: str) -> tuple[str, int]:
    """执行联网搜索，返回 (给模型的文本, 命中数)。"""
    try:
        results = _bing_search(query)
    except Exception as exc:  # 网络异常不影响主流程
        logger.warning("[web_search] query=%r failed: %s", query, exc)
        return f"联网搜索暂时不可用：{exc}", 0

    print(f"[web_search] query={query!r}, hits={len(results)}", flush=True)
    if not results:
        return "未搜索到相关结果。", 0

    lines = []
    for idx, item in enumerate(results, start=1):
        lines.append(f"{idx}. {item['title']}\n   链接：{item['url']}\n   摘要：{item['snippet']}")
    return "\n".join(lines), len(results)


try:
    from langchain_core.runnables import RunnableConfig
    from langchain_core.tools import tool
except ImportError:  # pragma: no cover
    RunnableConfig = dict  # type: ignore

    def tool(fn):  # type: ignore
        return fn


# =====================================================================
# 登录上下文（Context）：工具从 config["configurable"] 读取当前用户
# =====================================================================
def _get_context(config_: RunnableConfig | None) -> tuple[int | None, str, str | None]:
    cfg = (config_ or {}).get("configurable", {}) if isinstance(config_, dict) else {}
    return cfg.get("user_id"), cfg.get("username") or "用户", cfg.get("thread_id")


def _is_favorite_command(text: str) -> bool:
    text = (text or "").strip()
    if not text or len(text) > 40:
        return False
    return any(k in text for k in ("收藏", "删除", "清空"))


def get_latest_question_answer(
    db: Session,
    user_id: int,
    thread_id: str,
    exclude_message_id: int | None = None,
) -> tuple[str, str, str | None]:
    """取当前会话最近一道「题目」的用户提问与助手解析（跳过收藏指令本身）。"""
    user_rows = (
        db.query(Message)
        .filter(
            Message.user_id == user_id,
            Message.thread_id == thread_id,
            Message.role == "user",
        )
        .order_by(Message.id.desc())
        .limit(20)
        .all()
    )
    user_message = None
    for row in user_rows:
        if exclude_message_id is not None and row.id == exclude_message_id:
            continue
        if _is_favorite_command(row.content):
            continue
        user_message = row
        break

    assistant_message = (
        db.query(Message)
        .filter(
            Message.user_id == user_id,
            Message.thread_id == thread_id,
            Message.role == "assistant",
        )
        .order_by(Message.id.desc())
        .first()
    )

    question = user_message.content if user_message else "当前题目"
    image_url = user_message.image_url if user_message else None
    answer = assistant_message.content if assistant_message else "暂无解析内容。"
    return question, answer, image_url


@tool
def web_search(query: str) -> str:
    """联网搜索解题方法或相关知识点。query 为简洁的搜索关键词。"""
    text, _ = run_web_search(query)
    return text


@tool
def add_favorite(
    question: str = "",
    answer: str = "",
    config: RunnableConfig = None,
) -> str:
    """把当前会话最近一道题加入当前登录用户的收藏。可不传参数；question/answer 仅在无法自动获取最近题目时作为补充。"""
    user_id, username, thread_id = _get_context(config)
    if not user_id:
        return "无法获取当前登录用户，收藏失败。"

    with SessionLocal() as db:
        if thread_id:
            auto_q, auto_a, image_url = get_latest_question_answer(
                db, int(user_id), thread_id
            )
        else:
            auto_q, auto_a, image_url = "当前题目", "暂无解析内容。", None

        provided_q = (question or "").strip()
        provided_a = (answer or "").strip()
        if provided_q and _is_favorite_command(provided_q):
            provided_q = ""

        final_question = (
            provided_q
            or (auto_q if auto_q and auto_q != "当前题目" else "")
            or "当前题目"
        )
        final_answer = (
            provided_a
            or (auto_a if auto_a and auto_a != "暂无解析内容。" else "")
            or "暂无解析内容。"
        )

        favorite = Favorite(
            user_id=int(user_id),
            question=final_question,
            answer=final_answer,
            image_url=image_url,
            thread_id=thread_id,
        )
        db.add(favorite)
        db.commit()
        db.refresh(favorite)
        fav_id = favorite.id
        q_preview = final_question[:60]

    logger.info("[add_favorite] user=%s(%s) favorite_id=%s", username, user_id, fav_id)
    return f"已为 {username} 收藏本题（收藏 ID：{fav_id}，题干：{q_preview}）"


@tool
def list_favorites(config: RunnableConfig = None) -> str:
    """查看当前登录用户的收藏列表。"""
    user_id, username, _ = _get_context(config)
    if not user_id:
        return "无法获取当前登录用户，查询收藏失败。"

    with SessionLocal() as db:
        rows = (
            db.query(Favorite)
            .filter(Favorite.user_id == int(user_id))
            .order_by(Favorite.id.desc())
            .all()
        )
        if not rows:
            return f"{username} 还没有收藏任何题目。"

        lines = []
        for index, item in enumerate(rows, start=1):
            q = (item.question or "").replace("\n", " ").strip()
            lines.append(f"{index}. [收藏ID {item.id}] {q[:80]}")
    return f"{username} 的收藏列表（共 {len(rows)} 条）：\n" + "\n".join(lines)


@tool
def delete_favorite(favorite_id: int, config: RunnableConfig = None) -> str:
    """删除当前登录用户指定收藏 ID 的一条收藏。favorite_id 可通过 list_favorites 查看。"""
    user_id, username, _ = _get_context(config)
    if not user_id:
        return "无法获取当前登录用户，删除收藏失败。"

    with SessionLocal() as db:
        row = (
            db.query(Favorite)
            .filter(
                Favorite.id == int(favorite_id),
                Favorite.user_id == int(user_id),
            )
            .first()
        )
        if not row:
            return f"未找到收藏 ID 为 {favorite_id} 的记录（可能不存在或不属于 {username}）。"
        db.delete(row)
        db.commit()
    logger.info("[delete_favorite] user=%s favorite_id=%s", username, favorite_id)
    return f"已为 {username} 删除收藏 ID {favorite_id}。"


@tool
def clear_favorites(config: RunnableConfig = None) -> str:
    """清空当前登录用户的全部收藏。"""
    user_id, username, _ = _get_context(config)
    if not user_id:
        return "无法获取当前登录用户，清空收藏失败。"

    with SessionLocal() as db:
        count = (
            db.query(Favorite)
            .filter(Favorite.user_id == int(user_id))
            .delete(synchronize_session=False)
        )
        db.commit()
    logger.info("[clear_favorites] user=%s deleted=%s", username, count)
    return f"已为 {username} 清空全部收藏（共删除 {count} 条）。"


# =====================================================================
# 本地规则演示（未配置大模型 API Key 时自动降级，保证项目可直接运行）
# =====================================================================
def solve_locally(message: str, image_url: str | None) -> str:
    text = message.strip()

    if "搜索" in text or "联网" in text:
        result, hits = run_web_search(text)
        if hits:
            return (
                "## 联网搜索\n\n"
                f"已联网检索「{text}」，参考结果如下：\n\n"
                f"{result}\n\n"
                "> 当前后端未配置大模型 API Key，以上为本地降级模式返回的搜索结果。"
            )
        return f"已尝试联网检索。{result}"

    equation = re.search(
        r"([0-9a-zA-Z²³+\-−*/().= ]+)=([0-9a-zA-Z²³+\-−*/().= ]+)", text
    )
    if equation:
        return (
            "## 题目识别\n\n"
            f"识别到方程：**{equation.group(0).strip()}**\n\n"
            "## 解题步骤\n\n"
            "1. 移项并合并同类项。\n"
            "2. 检查是否可以因式分解。\n"
            "3. 使用求根公式或因式分解求出未知数。\n"
            "4. 将结果代回原方程检验。\n\n"
            "> 当前为本地规则演示。配置大模型 API Key 后，这里会输出完整解析。"
        )

    image_note = "已收到题目图片。" if image_url else "已收到文字题目。"

    return (
        "## 题目识别\n\n"
        f"{image_note}\n\n"
        "## 解题思路\n\n"
        "1. 明确已知条件和所求问题。\n"
        "2. 判断题目所属知识点。\n"
        "3. 选择对应公式或方法逐步推导。\n"
        "4. 检查计算结果。\n\n"
        "## 参考答案\n\n"
        "当前后端未配置大模型 API Key，因此使用本地演示回答。\n"
        "在后端 `.env` 中配置 `DASHSCOPE_API_KEY` 或 `DEEPSEEK_API_KEY` 后即可启用 LangChain Agent 真实解题。"
    )


async def _run_local(
    message: str,
    image_url: str | None,
    thread_id: str,
    user_id: int,
    username: str,
    db: Session,
    exclude_message_id: int | None = None,
) -> AsyncIterator[str]:
    text = message.strip()

    is_clear = ("清空" in text and "收藏" in text)
    is_delete = ("删除" in text and "收藏" in text) and not is_clear
    is_add = (
        "收藏" in text
        and "列表" not in text
        and not is_delete
        and not is_clear
        and any(k in text for k in ("刚才", "这道", "本题", "加入", "添加", "收藏这"))
    )
    is_list = ("收藏列表" in text or "我的收藏" in text) and not is_delete and not is_clear

    if is_add:
        result = add_favorite.func(
            question="",
            answer="",
            config={"configurable": {"user_id": user_id, "username": username, "thread_id": thread_id}},
        )
        answer_text = f"## 已加入收藏\n\n{result}"
        for index in range(0, len(answer_text), 12):
            yield answer_text[index:index + 12]
        return

    if is_list:
        result = list_favorites.func(
            config={"configurable": {"user_id": user_id, "username": username, "thread_id": thread_id}}
        )
        answer_text = f"## 我的收藏\n\n{result}"
        for index in range(0, len(answer_text), 12):
            yield answer_text[index:index + 12]
        return

    if is_delete:
        match = re.search(r"\d+", text)
        if match:
            result = delete_favorite.func(
                favorite_id=int(match.group(0)),
                config={"configurable": {"user_id": user_id, "username": username, "thread_id": thread_id}},
            )
        else:
            result = "请告诉我要删除的收藏 ID，例如「删除收藏 1」。"
        answer_text = f"## 删除收藏\n\n{result}"
        for index in range(0, len(answer_text), 12):
            yield answer_text[index:index + 12]
        return

    if is_clear:
        result = clear_favorites.func(
            config={"configurable": {"user_id": user_id, "username": username, "thread_id": thread_id}}
        )
        answer_text = f"## 清空收藏\n\n{result}"
        for index in range(0, len(answer_text), 12):
            yield answer_text[index:index + 12]
        return

    answer = solve_locally(message, image_url)
    for index in range(0, len(answer), 12):
        yield answer[index:index + 12]
        await asyncio.sleep(0.01)


# =====================================================================
# LangChain create_agent（配置了模型 API Key 时启用）
# =====================================================================
def _model_spec() -> dict | None:
    if config.DASHSCOPE_API_KEY:
        return {
            "api_key": config.DASHSCOPE_API_KEY,
            "base_url": config.DASHSCOPE_BASE_URL,
            "model": config.LLM_MODEL or "qwen-plus",
            "vision_model": config.VISION_MODEL or "qwen-vl-max",
            "supports_vision": True,
        }
    if config.DEEPSEEK_API_KEY:
        return {
            "api_key": config.DEEPSEEK_API_KEY,
            "base_url": config.DEEPSEEK_BASE_URL,
            "model": config.LLM_MODEL or "deepseek-chat",
            "vision_model": config.VISION_MODEL,
            "supports_vision": bool(config.VISION_MODEL),
        }
    if config.OPENAI_API_KEY or config.LLM_API_KEY:
        return {
            "api_key": config.OPENAI_API_KEY or config.LLM_API_KEY,
            "base_url": config.OPENAI_BASE_URL or config.LLM_BASE_URL or None,
            "model": config.LLM_MODEL or "gpt-4o-mini",
            "vision_model": config.VISION_MODEL,
            "supports_vision": bool(config.VISION_MODEL) or True,
        }
    return None


_model_cache: dict[str, object] = {}


def _get_model(vision: bool = False):
    spec = _model_spec()
    if not spec:
        return None
    use_vision = vision and spec.get("supports_vision")
    model_name = spec["vision_model"] if (use_vision and spec.get("vision_model")) else spec["model"]
    cache_key = f"{spec['api_key'][:6]}:{spec['base_url']}:{model_name}"
    if cache_key not in _model_cache:
        from langchain_openai import ChatOpenAI

        _model_cache[cache_key] = ChatOpenAI(
            model=model_name,
            api_key=spec["api_key"],
            base_url=spec["base_url"] or None,
            temperature=0.3,
            timeout=90,
            max_retries=1,
        )
    return _model_cache[cache_key]


def _image_url_for_model(image_url: str | None) -> str | None:
    """本地回退上传的 /uploads/xx.png 转成 base64 data URL，远端模型才能读取。"""
    if not image_url:
        return None
    path = None
    if image_url.startswith("/uploads/"):
        rel = unquote(image_url[len("/uploads/"):])
        candidate = (UPLOAD_DIR / rel).resolve()
        if UPLOAD_DIR.resolve() in candidate.parents and candidate.is_file():
            path = candidate
    if path is None:
        return image_url
    mime = mimetypes.guess_type(str(path))[0] or "image/png"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def _build_messages(
    db: Session,
    message: str,
    image_url: str | None,
    user_id: int,
    thread_id: str,
    exclude_message_id: int | None,
    supports_vision: bool,
) -> list:
    from langchain_core.messages import AIMessage, HumanMessage

    rows = (
        db.query(Message)
        .filter(
            Message.user_id == user_id,
            Message.thread_id == thread_id,
        )
        .order_by(Message.id.desc())
        .limit(21)
        .all()
    )
    rows.reverse()

    history = []
    for row in rows:
        if exclude_message_id is not None and row.id == exclude_message_id:
            continue
        if row.role == "user":
            history.append(HumanMessage(content=row.content))
        elif row.role == "assistant" and row.content.strip():
            history.append(AIMessage(content=row.content))
    history = history[-20:]

    if image_url:
        if supports_vision:
            data_url = _image_url_for_model(image_url)
            current = HumanMessage(
                content=[
                    {"type": "text", "text": message},
                    {"type": "image_url", "image_url": {"url": data_url}},
                ]
            )
        else:
            current = HumanMessage(
                content=f"{message}\n\n（用户上传了题目图片：{image_url}，但当前模型不支持图片输入，请提示用户手动输入题目文字或配置视觉模型。）"
            )
    else:
        current = HumanMessage(content=message)

    return [*history, current]


async def _run_with_agent(
    message: str,
    image_url: str | None,
    thread_id: str,
    user_id: int,
    username: str,
    db: Session,
    exclude_message_id: int | None,
) -> AsyncIterator[str]:
    from langchain.agents import create_agent
    from langchain_core.messages import AIMessageChunk, ToolMessage

    spec = _model_spec() or {}
    model = _get_model(vision=bool(image_url))
    if model is None:
        raise RuntimeError("未配置大模型")

    supports_vision = bool(spec.get("supports_vision"))
    messages = _build_messages(
        db, message, image_url, user_id, thread_id, exclude_message_id, supports_vision
    )

    agent = create_agent(
        model,
        tools=[web_search, add_favorite, list_favorites, delete_favorite, clear_favorites],
        system_prompt=SYSTEM_PROMPT,
    )
    agent_config = {
        "configurable": {
            "user_id": user_id,
            "username": username,
            "thread_id": thread_id,
        },
        "recursion_limit": 25,
    }

    async for chunk, metadata in agent.astream(
        {"messages": messages},
        config=agent_config,
        stream_mode="messages",
    ):
        if isinstance(chunk, ToolMessage):
            _preview = json.dumps(str(chunk.content), ensure_ascii=False)[:160]
            logger.info("[tool] %s -> %s", getattr(chunk, "name", "tool"), _preview)
            continue
        if isinstance(chunk, AIMessageChunk):
            content = chunk.content
            if isinstance(content, str) and content:
                yield content
            elif isinstance(content, list):
                for part in content:
                    if isinstance(part, dict) and part.get("type") == "text" and part.get("text"):
                        yield part["text"]


async def run_agent(
    message: str,
    image_url: str | None,
    thread_id: str,
    user_id: int,
    username: str,
    db: Session,
    exclude_message_id: int | None = None,
) -> AsyncIterator[str]:
    if _model_spec() is None:
        async for chunk in _run_local(
            message, image_url, thread_id, user_id, username, db, exclude_message_id
        ):
            yield chunk
        return

    try:
        async for chunk in _run_with_agent(
            message, image_url, thread_id, user_id, username, db, exclude_message_id
        ):
            yield chunk
    except Exception:
        logger.exception("[agent] LangChain Agent 调用失败")
        yield "\n\n解题服务暂时不可用，请稍后重试（也可检查后端日志确认模型 API Key 与网络是否正常）。"
