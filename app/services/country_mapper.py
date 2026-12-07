"""Normalize REST Countries payloads to a stable internal model."""
from typing import Any


def normalize_country(raw: dict[str, Any]) -> dict[str, Any]:
    name = raw.get("name") or raw.get("names") or {}
    currencies = raw.get("currencies") or {}
    if isinstance(currencies, dict):
        currency_values = [f"{v.get('name', 'Unavailable')} ({code})" for code, v in currencies.items() if isinstance(v, dict)]
    elif isinstance(currencies, list):
        currency_values = [f"{item.get('name', 'Unavailable')} ({item.get('code')})" if item.get("code") else item.get("name", "Unavailable") for item in currencies if isinstance(item, dict)]
    else:
        currency_values = []
    languages = raw.get("languages") or {}
    if isinstance(languages, list):
        language_values = [item.get("name") or item.get("english_name") or item.get("english") or item.get("native_name") for item in languages if isinstance(item, dict)]
    elif isinstance(languages, dict):
        language_values = list(languages.values())
    else:
        language_values = []
    idd = raw.get("idd") or {}
    calling_codes = [f"{idd.get('root', '')}{suffix}" for suffix in idd.get("suffixes", []) if idd.get("root")]
    if not calling_codes:
        calling_codes = raw.get("calling_codes") or []
    raw_flag = raw.get("flag")
    flag = raw.get("flags") or (raw_flag if isinstance(raw_flag, dict) else {})
    coat = raw.get("coatOfArms") or {}
    capitals = raw.get("capital")
    if capitals is None:
        capitals = [item.get("name") for item in (raw.get("capitals") or []) if isinstance(item, dict) and item.get("name")]
    area = raw.get("area")
    if isinstance(area, dict):
        area = area.get("kilometers")
    classification = raw.get("classification") or {}
    memberships = raw.get("memberships") or {}
    cars = raw.get("cars") or {}
    return {
        "name": name.get("common"), "official_name": name.get("official"), "capital": capitals or [],
        "population": raw.get("population"), "region": raw.get("region"), "subregion": raw.get("subregion"),
        "currency": currency_values, "languages": [value for value in language_values if value], "area": area,
        "time_zones": raw.get("timezones") or [], "continents": raw.get("continents") or [], "borders": raw.get("borders") or [],
        "independent": raw.get("independent", classification.get("sovereign")), "un_member": raw.get("unMember", classification.get("un_member", memberships.get("un"))), "driving_side": cars.get("driving_side") or (raw.get("car") or {}).get("side"),
        "calling_codes": calling_codes, "top_level_domains": raw.get("tld") or raw.get("tlds") or [], "flag_emoji": flag.get("emoji") or (raw_flag if isinstance(raw_flag, str) else None),
        "flag_url": flag.get("png") or flag.get("svg") or flag.get("url_png") or flag.get("url_svg"), "coat_of_arms_url": coat.get("png") or coat.get("svg"),
        "_alt_names": [name.get("common", ""), name.get("official", ""), *(name.get("alternates") or []), *[a for a in (raw.get("altSpellings") or []) if isinstance(a, str)]],
    }
