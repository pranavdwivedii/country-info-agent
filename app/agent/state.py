from typing import Any, TypedDict
from app.agent.intent import CountryIntent


class AgentState(TypedDict, total=False):
    question: str
    intent: CountryIntent
    valid: bool
    country_data: dict[str, Any] | None
    error: str | None
    answer: str
    mode: str
