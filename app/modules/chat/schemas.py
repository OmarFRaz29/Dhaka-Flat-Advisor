from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class HistoryMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    conversation_id: Optional[int] = Field(None, description="Age-r conversation continue korte")
    history: list[HistoryMessage] = Field(default_factory=list, max_length=30,
                                          description="Notun conversation e age-r message gulo (optional)")


class ToolCallInfo(BaseModel):
    name: str
    arguments: dict[str, Any]
    result: dict[str, Any]


class ChatResponse(BaseModel):
    conversation_id: int
    reply: str
    tool_calls: list[ToolCallInfo]


class ConversationOut(BaseModel):
    id: int
    title: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class MessageOut(BaseModel):
    id: int
    role: str
    content: str
    tool_calls: Optional[list[dict[str, Any]]] = None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)
