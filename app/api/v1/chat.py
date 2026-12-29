import logging

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.agent_service import run_agent
from app.deps import get_current_user, get_db
from app.models import Message
from app.models.schemas import ChatRequest, MessageResponse

logger = logging.getLogger("photo-solver")

router = APIRouter(prefix="/chat", tags=["chat"])


def save_message(
    db: Session,
    user_id: int,
    thread_id: str,
    role: str,
    content: str,
    image_url: str | None = None,
) -> Message:
    message = Message(
        user_id=user_id,
        thread_id=thread_id,
        role=role,
        content=content,
        image_url=image_url,
    )
    db.add(message)
    db.commit()
    db.refresh(message)
    return message


@router.get("/messages")
def get_messages(
    thread_id: str,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Message)
        .filter(
            Message.user_id == user.id,
            Message.thread_id == thread_id,
        )
        .order_by(Message.id.asc())
        .all()
    )

    return {
        "messages": [
            MessageResponse(
                id=item.id,
                role=item.role,
                content=item.content,
                image_url=item.image_url,
                created_at=item.created_at,
            ).model_dump()
            for item in rows
        ]
    }


@router.delete("/messages")
def clear_messages(
    thread_id: str,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.query(Message).filter(
        Message.user_id == user.id,
        Message.thread_id == thread_id,
    ).delete()
    db.commit()
    return {"ok": True}


@router.post("/stream")
async def stream_chat(
    body: ChatRequest,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not body.message.strip():
        raise HTTPException(status_code=400, detail="问题内容不能为空")

    user_message = save_message(
        db=db,
        user_id=user.id,
        thread_id=body.thread_id,
        role="user",
        content=body.message,
        image_url=body.image_url,
    )

    user_id = user.id
    username = user.username
    thread_id = body.thread_id
    message = body.message
    image_url = body.image_url
    user_message_id = user_message.id

    async def generate():
        answer_parts: list[str] = []

        try:
            async for chunk in run_agent(
                message=message,
                image_url=image_url,
                thread_id=thread_id,
                user_id=user_id,
                username=username,
                db=db,
                exclude_message_id=user_message_id,
            ):
                if chunk:
                    answer_parts.append(chunk)
                    yield chunk
        except Exception as exc:
            logger.exception("[chat/stream] 生成回复失败")
            error_text = f"\n\n解题失败：{exc}"
            answer_parts.append(error_text)
            yield error_text
        finally:
            answer = "".join(answer_parts)
            if answer.strip():
                try:
                    save_message(
                        db=db,
                        user_id=user_id,
                        thread_id=thread_id,
                        role="assistant",
                        content=answer,
                    )
                except Exception:
                    logger.exception("[chat/stream] 保存助手回复失败")

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "X-Accel-Buffering": "no",
        },
    )
