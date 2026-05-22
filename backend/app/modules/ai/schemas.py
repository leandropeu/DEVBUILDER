from datetime import datetime

from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: str = Field(pattern="^(system|user|assistant|tool)$")
    content: str = Field(min_length=1)


class ChatRequest(BaseModel):
    user_id: int | None = None
    project_id: int = Field(ge=1)
    messages: list[ChatMessage] = Field(min_length=1)
    purpose: str = Field(default="general", min_length=1)
    max_tokens: int = Field(default=1024, ge=1, le=8192)
    temperature: float = Field(default=0.2, ge=0, le=2)
    preferred_provider: str | None = None


class ChatResponse(BaseModel):
    provider: str
    model: str
    content: str
    estimated_input_tokens: int
    estimated_output_tokens: int
    degraded: bool = False


class AIRunItem(BaseModel):
    id: int
    user_id: int
    project_id: int
    provider: str
    model: str
    purpose: str
    estimated_input_tokens: int
    estimated_output_tokens: int
    degraded: bool
    error: str | None = None
    created_at: datetime
