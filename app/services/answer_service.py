"""Conversational, deterministic answer formatting grounded in API values."""
import logging
from app.agent.intent import CountryIntent

logger = logging.getLogger(__name__)
LABELS = {"name":"Name", "official_name":"Official name", "capital":"Capital", "population":"Population", "region":"Region", "subregion":"Subregion", "currency":"Currency", "languages":"Languages", "area":"Area", "time_zones":"Time zones", "continents":"Continents", "borders":"Borders", "independent":"Independent", "un_member":"UN member", "driving_side":"Driving side", "calling_codes":"Calling codes", "top_level_domains":"Top-level domains", "flag_emoji":"Flag emoji", "flag_url":"Flag URL", "coat_of_arms_url":"Coat of arms URL"}
def _value(field: str, value):
    if value is None or value == [] or value == "": return "Unavailable in the source data"
    if field in ("capital", "languages", "time_zones", "continents", "borders", "currency", "calling_codes", "top_level_domains"):
        return ", ".join(map(str, value)) if value else "Unavailable in the source data"
    if field == "population": return f"{value:,}"
    if field == "area": return f"{value:,.0f} km²"
    if isinstance(value, bool): return "Yes" if value else "No"
    return str(value)

def _clause(field: str, value, country: str) -> str:
    text = _value(field, value)
    phrases = {
        "name": f"the common name is {text}",
        "official_name": f"the official name is {text}",
        "capital": f"the capital of {country} is {text}",
        "population": f"{country}'s population is {text}",
        "region": f"{country} is in the {text} region",
        "subregion": f"{country} is in the {text} subregion",
        "currency": f"{country} uses {text}",
        "languages": f"the listed languages in {country} are {text}",
        "area": f"{country}'s area is {text}",
        "time_zones": f"{country}'s time zones are {text}",
        "continents": f"{country} is part of {text}",
        "borders": f"{country}'s neighboring country codes are {text}",
        "independent": f"{country}'s independent status is {text.lower()}",
        "un_member": f"{country}'s UN member status is {text.lower()}",
        "driving_side": f"traffic in {country} keeps to the {text} side",
        "calling_codes": f"{country}'s calling code(s) are {text}",
        "top_level_domains": f"{country}'s top-level domain(s) are {text}",
        "flag_emoji": f"{country}'s flag emoji is {text}",
        "flag_url": f"{country}'s flag image is available at {text}",
        "coat_of_arms_url": f"{country}'s coat of arms image is available at {text}",
    }
    return phrases.get(field, f"{LABELS.get(field, field)}: {text}")

async def synthesize(intent: CountryIntent, data: dict, mode: str) -> str:
    fields = [field for field in intent.requested_fields if field in LABELS]
    country = data.get("name") or intent.country or "the requested country"
    clauses = [_clause(field, data.get(field), country) for field in fields]
    if len(clauses) <= 3:
        answer = "Here you go — " + "; ".join(clauses) + "."
    else:
        answer = f"Here’s what I found for {country}:\n" + "\n".join(
            f"- **{LABELS[field]}:** {_value(field, data.get(field))}" for field in fields
        )
    logger.info("answer_synthesized mode=%s fields=%d", mode, len(fields))
    return answer + "\n\nSource: REST Countries API"
