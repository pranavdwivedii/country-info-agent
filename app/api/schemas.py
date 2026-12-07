from pydantic import BaseModel, Field

class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=500)

class ChatResponse(BaseModel):
    success: bool
    question: str
    country: str | None = None
    requested_fields: list[str] = Field(default_factory=list)
    answer: str
    source: str = "REST Countries API"
    mode: str = "fallback"
    error: str | None = None

class HealthResponse(BaseModel):
    status: str
    environment: str
    llm_mode: str
