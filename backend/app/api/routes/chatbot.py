from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.chatbot import ChatbotQueryRequest, ChatbotQueryResponse
from app.services.chatbot_service import answer_task_question

router = APIRouter(prefix="/chatbot", tags=["AI Chatbot"])


@router.post(
    "/query",
    response_model=ChatbotQueryResponse,
    summary="Ask AI Chatbot about tasks in PostgreSQL",
)
async def query_chatbot(
    payload: ChatbotQueryRequest,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> ChatbotQueryResponse:
    """Answer natural-language questions about live tasks stored in PostgreSQL."""
    return await answer_task_question(db=db, question=payload.question)
