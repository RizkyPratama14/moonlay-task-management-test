from typing import List
from pydantic import BaseModel, Field

from app.schemas.task import TaskResponse


class ChatbotQueryRequest(BaseModel):
    """Natural language question payload for POST /chatbot/query."""

    question: str = Field(..., min_length=2, max_length=500)


class ChatbotQueryResponse(BaseModel):
    """AI Chatbot answer with provider metadata and matched tasks."""

    answer: str
    provider: str
    matched_tasks: List[TaskResponse] = Field(default_factory=list)
