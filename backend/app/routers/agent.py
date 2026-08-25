from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.agents.chat_graph import run_chat
from app.auth import get_current_user
from app.database import get_db
from app.models import User
from app.schemas import ChatRequest, ChatResponse

router = APIRouter(prefix="/agent", tags=["agent"])


@router.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    reply = run_chat(db, student_id=user.id, message=payload.message, application_id=payload.application_id)
    return ChatResponse(reply=reply)
