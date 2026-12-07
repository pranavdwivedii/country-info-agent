import logging
from app.agent.intent import extract_intent
from app.agent.state import AgentState
from app.tools.country_api import fetch_country, CountryAPIError
from app.services.answer_service import synthesize

logger = logging.getLogger(__name__)

async def intent_node(state: AgentState) -> AgentState:
    intent, mode = extract_intent(state.get("question", ""))
    logger.info("intent_extracted valid=%s country=%s fields=%s mode=%s", intent.is_valid, intent.country, intent.requested_fields, mode)
    return {"intent": intent, "mode": mode}

async def validation_node(state: AgentState) -> AgentState:
    intent = state["intent"]
    if not intent.is_valid or not intent.country:
        message = intent.message or "Please ask about one country and at least one supported information field."
        return {"valid": False, "error": message, "answer": message}
    return {"valid": True}

async def retrieval_node(state: AgentState) -> AgentState:
    try:
        data = await fetch_country(state["intent"].country or "")
        return {"country_data": data}
    except CountryAPIError as exc:
        logger.warning("country_api_failure code=%s", exc.code)
        return {"error": str(exc), "country_data": None}
    except Exception as exc:
        logger.exception("unexpected_country_retrieval_error")
        return {"error": "The country data service encountered an unexpected error.", "country_data": None}

async def synthesis_node(state: AgentState) -> AgentState:
    if state.get("error"):
        return {"answer": f"{state['error']}\n\nSource: REST Countries API"}
    data = state.get("country_data")
    if not data:
        return {"answer": "I couldn't retrieve country information right now. Please try again later.\n\nSource: REST Countries API"}
    return {"answer": await synthesize(state["intent"], data, state.get("mode", "fallback"))}
