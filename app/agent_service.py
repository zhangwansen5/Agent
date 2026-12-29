import re
from collections.abc import AsyncIterator

from sqlalchemy.orm import Session

from app.models import Favorite, Message



def web_search(query: str) -> str:
    print(f"[web_search] query={query!r}, hits=0")
    return "当前未配置真实搜索服务。"


def add_favorite(
    question: str,
    answer: str,
    db: Session,
    user_id: int,
    thread_id: str | None = None,
    image_url: str | None = None,
) -> str:
    favorite = Favorite(
        user_id=user_id,
        question=question,
        answer=answer,
        image_url=image_url,
        thread_id=thread_id,
    )
    db.add(favorite)
    db.commit()
    db.refresh(favorite)
    return f"已收藏本题，收藏 ID：{favorite.id}"


def list_favorites(db: Session, user_id: int) -> str:
    rows = (
        db.query(Favorite)
        .filter(Favorite.user_id == user_id)
        .order_by(Favorite.id.desc())
        .all()
    )

    if not rows:
        return "你还没有收藏任何题目。"

    return "\n".join(
        f"{index}. {item.question}"
        for index, item in enumerate(rows, start=1)
    )


def get_latest_question_answer(
    db: Session,
    user_id: int,
    thread_id: str,
) -> tuple[str, str, str | None]:
    user_message = (
        db.query(Message)
        .filter(
            Message.user_id == user_id,
            Message.thread_id == thread_id,
            Message.role == "user",
        )
        .order_by(Message.id.desc())
        .first()
    )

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


def solve_locally(message: str, image_url: str | None) -> str:
    text = message.strip()

    if "搜索" in text or "联网" in text:
        web_search(text)
        return "已尝试联网检索。当前本地模式没有配置真实搜索 API。"

    equation = re.search(r"([0-9xX²³+\-*/().= ]+)=([0-9xX²³+\-*/().= ]+)", text)
    if equation:
        return (
            "## 题目识别\n\n"
            f"识别到方程：**{equation.group(0).strip()}**\n\n"
            "## 解题步骤\n\n"
            "1. 移项并合并同类项。\n"
            "2. 检查是否可以因式分解。\n"
            "3. 使用求根公式或因式分解求出未知数。\n"
            "4. 将结果代回原方程检验。\n\n"
            "> 当前为本地规则演示。接入大模型后，这里会输出完整解析。"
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
        "当前后端未配置大模型 API Key，因此使用本地演示回答。"
    )


async def run_agent(
    message: str,
    image_url: str | None,
    thread_id: str,
    user_id: int,
    username: str,
    db: Session,
) -> AsyncIterator[str]:
    text = message.strip()

    if "收藏" in text and ("刚才" in text or "这道" in text or "本题" in text):
        question, answer, old_image = get_latest_question_answer(
            db,
            user_id,
            thread_id,
        )
        result = add_favorite(
            question=question,
            answer=answer,
            db=db,
            user_id=user_id,
            thread_id=thread_id,
            image_url=old_image or image_url,
        )
        yield f"已为你收藏本题。\n\n{result}"
        return

    if "收藏列表" in text or "我的收藏" in text:
        result = list_favorites(db, user_id)
        yield f"## 我的收藏\n\n{result}"
        return

    answer = solve_locally(message, image_url)

    for index in range(0, len(answer), 12):
        yield answer[index:index + 12]
