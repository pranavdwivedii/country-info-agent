import logging
from fastapi import APIRouter, HTTPException
from app.api.schemas import ChatRequest, ChatResponse, HealthResponse
from app.agent.graph import country_graph
from app.config import get_settings

logger = logging.getLogger(__name__)
router = APIRouter()

@router.get("/health", response_model=HealthResponse)
async def health():
    settings = get_settings()
    return HealthResponse(status="ok", environment=settings.app_env, llm_mode="llm" if settings.llm_enabled else "fallback")

@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=422, detail="Question cannot be blank.")
    logger.info("chat_request_received length=%d", len(question))
    try:
        result = await country_graph.ainvoke({"question": question})
        intent = result.get("intent")
        error = result.get("error")
        return ChatResponse(success=not bool(error) and bool(result.get("valid")), question=question,
                            country=intent.country if intent else None,
                            requested_fields=intent.requested_fields if intent else [], answer=result.get("answer", ""),
                            mode=result.get("mode", "fallback"), error=error)
    except Exception:
        logger.exception("graph_execution_failed")
        return ChatResponse(success=False, question=question, answer="The agent encountered an unexpected error. Please try again.", error="internal_error")
