"""REST Countries client with bounded TTL cache and transient retries."""
import logging, time, unicodedata
from collections import OrderedDict
from urllib.parse import quote
import httpx
from app.config import get_settings
from app.services.country_mapper import normalize_country

logger = logging.getLogger(__name__)
class CountryAPIError(Exception):
    def __init__(self, message: str, code: str = "api_error"):
        self.code = code
        super().__init__(message)

_cache: OrderedDict[str, tuple[float, dict]] = OrderedDict()

def _key(value: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", value).casefold() if not unicodedata.combining(c)).strip()

async def fetch_country(country: str) -> dict:
    settings = get_settings()
    cache_key = _key(country)
    now = time.monotonic()
    cached = _cache.get(cache_key)
    if cached and cached[0] > now:
        _cache.move_to_end(cache_key)
        return cached[1]
    _cache.pop(cache_key, None)
    base_url = settings.rest_countries_base_url.rstrip('/')
    is_v3 = "/v3" in base_url
    if is_v3:
        url = f"{base_url}/name/{quote(country, safe='')}"
        params = {"fullText": "true"}
    else:
        url = f"{base_url}/name"
        params = {"q": country, "limit": "100"}
    headers = {"Authorization": f"Bearer {settings.rest_countries_api_key}"} if settings.rest_countries_api_key else {}
    logger.info("country_api_request country=%s credential_configured=%s", country, bool(settings.rest_countries_api_key))
    attempts = max(1, settings.retry_attempts)
    data = None
    # REST Countries may redirect between canonical host/path variants.
    async with httpx.AsyncClient(timeout=settings.api_timeout, follow_redirects=True, max_redirects=5) as client:
        for attempt in range(attempts):
            try:
                response = await client.get(url, params=params, headers=headers)
                if response.status_code == 404:
                    raise CountryAPIError(f"I couldn't find a country matching '{country}'. Check the spelling and try again.", "not_found")
                if response.status_code in (401, 403):
                    raise CountryAPIError("The country data service rejected its API credentials. Configure REST_COUNTRIES_API_KEY and try again.", "authentication_error")
                if response.status_code == 429:
                    if attempt + 1 == attempts:
                        raise CountryAPIError("The country data service is rate limiting requests. Please try again shortly.", "rate_limited")
                    wait = min(2.0, settings.retry_backoff_seconds * (2 ** attempt))
                    await __import__("asyncio").sleep(wait)
                    continue
                if response.status_code >= 500:
                    if attempt + 1 == attempts:
                        raise CountryAPIError("The country data service is temporarily unavailable. Please try again later.", "upstream_error")
                    await __import__("asyncio").sleep(min(2.0, settings.retry_backoff_seconds * (2 ** attempt)))
                    continue
                response.raise_for_status()
                data = response.json()
                break
            except CountryAPIError:
                raise
            except httpx.TimeoutException as exc:
                if attempt + 1 == attempts:
                    raise CountryAPIError("The country data request timed out. Please try again.", "timeout") from exc
                await __import__("asyncio").sleep(min(2.0, settings.retry_backoff_seconds * (2 ** attempt)))
            except httpx.HTTPStatusError as exc:
                raise CountryAPIError("The country data service returned an error.", "upstream_error") from exc
            except (httpx.RequestError, ValueError) as exc:
                if attempt + 1 == attempts:
                    code = "invalid_response" if isinstance(exc, ValueError) else "network_error"
                    raise CountryAPIError("The country data service could not be reached or returned invalid data.", code) from exc
                await __import__("asyncio").sleep(min(2.0, settings.retry_backoff_seconds * (2 ** attempt)))
    if isinstance(data, dict):
        data_block = data.get("data")
        if isinstance(data_block, dict):
            demo_notice = data_block.get("_demo")
            if demo_notice:
                raise CountryAPIError("REST Countries returned demo sample data. Set REST_COUNTRIES_API_KEY to an account key for real country lookups.", "demo_data")
            if isinstance(data_block.get("objects"), list):
                data = data_block["objects"]
    if not isinstance(data, list) or not data:
        raise CountryAPIError("The country data service returned no usable country record.", "invalid_response")
    candidates = [normalize_country(item) for item in data if isinstance(item, dict)]
    if not candidates:
        raise CountryAPIError("The country data service returned malformed country data.", "invalid_response")
    exact = [item for item in candidates if any(_key(n) == cache_key for n in item.get("_alt_names", []) if n)]
    if len(exact) > 1:
        raise CountryAPIError(f"'{country}' matches more than one country. Please use a more specific name.", "ambiguous")
    if not exact:
        names = [item.get("name") for item in candidates if item.get("name")]
        if not names:
            raise CountryAPIError("The country data service returned malformed country data.", "invalid_response")
        raise CountryAPIError(f"No exact country match was returned for '{country}' (the service returned {', '.join(names)}). Please verify the country name or API credentials.", "not_found")
    selected = exact[0]
    _cache[cache_key] = (time.monotonic() + max(0, settings.cache_ttl_seconds), selected)
    _cache.move_to_end(cache_key)
    while len(_cache) > max(1, settings.cache_max_entries):
        _cache.popitem(last=False)
    logger.info("country_data_retrieved country=%s", selected.get("name"))
    return selected
