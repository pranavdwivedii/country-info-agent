import pytest
from app.tools.country_api import _cache
from app.config import get_settings

@pytest.fixture(autouse=True)
def clear_country_cache():
    _cache.clear()
    get_settings.cache_clear()
    yield
    _cache.clear()
    get_settings.cache_clear()
