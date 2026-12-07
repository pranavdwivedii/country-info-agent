"""Structured intent extraction with an optional provider-backed extractor."""
import logging
import re
from typing import Literal
from pydantic import BaseModel, Field
from app.config import get_settings

logger = logging.getLogger(__name__)
FIELDS = ("name", "official_name", "capital", "population", "region", "subregion", "currency", "languages", "area", "time_zones", "continents", "borders", "independent", "un_member", "driving_side", "calling_codes", "top_level_domains", "flag_emoji", "flag_url", "coat_of_arms_url")
ALIASES = {
    "name": ("country name", "name of"), "official_name": ("official name", "officially called"), "capital": ("capital",), "population": ("population", "people", "inhabitants"),
    "region": ("region",), "subregion": ("subregion",), "currency": ("currency", "currencies", "money"),
    "languages": ("language", "languages", "spoken"), "area": ("area", "size", "square kilometer"),
    "time_zones": ("time zone", "time zones", "timezone"), "continents": ("continent", "continents"), "borders": ("border", "borders", "neighboring countries"),
    "independent": ("independent", "independence"), "un_member": ("un member", "un membership", "united nations"), "driving_side": ("driving side", "drive on", "driving"),
    "calling_codes": ("calling code", "calling codes", "phone code", "dialing code"), "top_level_domains": ("top-level domain", "top level domain", "domain"),
    "flag_emoji": ("flag emoji", "emoji flag"), "flag_url": ("flag url", "flag image", "flag"), "coat_of_arms_url": ("coat of arms",),
}


class CountryIntent(BaseModel):
    country: str | None = None
    requested_fields: list[str] = Field(default_factory=list)
    all_fields: bool = False
    is_valid: bool = False
    message: str | None = None


def _fallback_extract(question: str) -> CountryIntent:
    text = question.strip()
    if not text:
        return CountryIntent(message="Please enter a question about one country.")
    low = text.lower()
    all_fields = any(p in low for p in ("all available information", "complete information", "everything about", "all information", "tell me about"))
    requested = [f for f, aliases in ALIASES.items() if any(a in low for a in aliases)]
    if all_fields:
        requested = list(FIELDS)
    # Strip common query phrasing and field references, leaving a likely country phrase.
    candidate = re.sub(r"[?!.]", " ", text)
    patterns = [r"\b(?:what|which|where|tell me|give me|show me|list|provide)\b.*?\b(?:of|for|about|in|on|does|do|is)\b\s+", r"^\s*(?:country information for|information about|all available information about|complete information about)\s+"]
    for pattern in patterns:
        candidate = re.sub(pattern, "", candidate, flags=re.I)
    for aliases in ALIASES.values():
        for alias in aliases:
            candidate = re.sub(r"\b" + re.escape(alias) + r"\b", " ", candidate, flags=re.I)
    candidate = re.sub(r"\b(?:the|a|an|and|is|are|does|do|use|uses|used|spoken|of|for|in|on|country|please|what|which|how|much|many)\b", " ", candidate, flags=re.I)
    country = re.sub(r"\s+", " ", candidate).strip(" ,:-")
    country = re.sub(r"^(?:of|for|about|in)\s+", "", country, flags=re.I).strip()
    if not requested and not all_fields:
        # Unsupported-field queries still get a useful unsupported-request response
        # when the country is named in a common trailing prepositional phrase.
        tail = re.search(r"\b(?:of|for|about|in)\s+([^?!.]+?)\s*[?!.]*$", text, flags=re.I)
        if tail:
            country = re.sub(r"^the\s+", "", tail.group(1).strip(), flags=re.I)
    if not country or len(country) > 80:
        return CountryIntent(requested_fields=requested, all_fields=all_fields, message="I couldn't identify a country in that question.")
    if not requested and not all_fields:
        return CountryIntent(country=country, message="I can answer questions about the supported country information fields.")
    return CountryIntent(country=country, requested_fields=requested, all_fields=all_fields, is_valid=True)


def extract_intent(question: str) -> tuple[CountryIntent, str]:
    settings = get_settings()
    if settings.llm_enabled:
        try:
            from langchain_openai import ChatOpenAI
            model = ChatOpenAI(model=settings.llm_model, api_key=settings.llm_api_key, temperature=0).with_structured_output(CountryIntent)
            schema = ", ".join(FIELDS)
            result = model.invoke(f"Extract one country and requested fields from this user question. Supported fields: {schema}. Set all_fields when all information is requested; set is_valid only when one country and supported fields are clear. Return no facts. Question: {question}")
            if isinstance(result, CountryIntent):
                return result, "llm"
            return CountryIntent.model_validate(result), "llm"
        except Exception as exc:
            logger.warning("llm_intent_failed; falling back: %s", type(exc).__name__)
    return _fallback_extract(question), "fallback"
