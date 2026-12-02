from typing import List
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from app.ai.virtual_caregiver import run_virtual_caregiver_chat, stream_virtual_caregiver_chat
from app.database import get_db
from app.models import ChatMessage, User
from app.schemas import AiChatRequest, AiChatResponse, ChatMessageOut
from app.security.rbac import require_primary_user

router = APIRouter(prefix="/api/v1/ai", tags=["AI Virtual Caregiver"])


@router.post("/chat", response_model=AiChatResponse)
async def chat_with_virtual_caregiver(
    payload: AiChatRequest,
    current_user: User = Depends(require_primary_user),
    db: Session = Depends(get_db),
):
    result = await run_virtual_caregiver_chat(db, current_user.id, payload.message.strip())
    return AiChatResponse(**result)


@router.post("/chat/stream")
async def stream_chat_with_virtual_caregiver(
    payload: AiChatRequest,
    current_user: User = Depends(require_primary_user),
    db: Session = Depends(get_db),
):
    async def _event_stream():
        async for chunk in stream_virtual_caregiver_chat(db, current_user.id, payload.message.strip()):
            yield f"data: {chunk}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(_event_stream(), media_type="text/event-stream")


@router.get("/history", response_model=List[ChatMessageOut])
def get_chat_history(
    current_user: User = Depends(require_primary_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(ChatMessage)
        .filter(ChatMessage.user_id == current_user.id)
        .order_by(ChatMessage.created_at.asc())
        .limit(100)
        .all()
    )
    return [
        ChatMessageOut(
            id=r.id,
            sender=r.sender,
            content=r.content,
            is_emergency_escalation=r.is_emergency_escalation,
            created_at=r.created_at,
        )
        for r in rows
    ]


@router.delete("/history")
def clear_chat_history(
    current_user: User = Depends(require_primary_user),
    db: Session = Depends(get_db),
):
    db.query(ChatMessage).filter(ChatMessage.user_id == current_user.id).delete()
    db.commit()
    return {"message": "Chat history cleared"}
