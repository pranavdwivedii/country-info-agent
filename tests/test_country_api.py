import httpx, pytest
from app.tools.country_api import fetch_country, CountryAPIError
REAL_ASYNC_CLIENT = httpx.AsyncClient

def payload(name="Japan"):
    return [{"name":{"common":name,"official":name},"population":100,"capital":["Tokyo"],"currencies":{"JPY":{"name":"Japanese yen"}},"languages":{"jpn":"Japanese"},"flags":{"png":"https://flag"}}]

@pytest.mark.asyncio
async def test_mapping_and_currency(monkeypatch):
    async def handler(request): return httpx.Response(200,json=payload(),request=request)
    monkeypatch.setattr(httpx,"AsyncClient",lambda **kw:REAL_ASYNC_CLIENT(transport=httpx.MockTransport(handler),**kw))
    data=await fetch_country("Japan")
    assert data["currency"] == ["Japanese yen (JPY)"]
    assert data["capital"] == ["Tokyo"]
    assert data["area"] is None

@pytest.mark.asyncio
async def test_redirect_is_followed(monkeypatch):
    async def handler(request):
        if request.url.path.endswith("/name"):
            return httpx.Response(301,headers={"Location":"https://api.restcountries.com/countries/v5/name/"},request=request)
        return httpx.Response(200,json=payload(),request=request)
    monkeypatch.setattr(httpx,"AsyncClient",lambda **kw:REAL_ASYNC_CLIENT(transport=httpx.MockTransport(handler),**kw))
    data=await fetch_country("Japan")
    assert data["name"] == "Japan"

@pytest.mark.asyncio
async def test_v5_payload_and_bearer_token(monkeypatch):
    async def handler(request):
        assert request.headers["authorization"] == "Bearer test-token"
        assert request.url.path.endswith("/name")
        assert request.url.params["q"] == "Brazil"
        return httpx.Response(200,json={"data":{"objects":[{"names":{"common":"Brazil","official":"Federative Republic of Brazil"},"capitals":[{"name":"Brasília"}],"population":212000000,"region":"Americas","currencies":{"BRL":{"name":"Brazilian real"}},"languages":[{"name":"Portuguese"}],"area":{"kilometers":8510000},"flag":{"emoji":"🇧🇷","url_svg":"https://flags.example/br.svg"},"classification":{"un_member":True}}]}},request=request)
    monkeypatch.setenv("REST_COUNTRIES_API_KEY", "test-token")
    from app.config import get_settings
    get_settings.cache_clear()
    monkeypatch.setattr(httpx,"AsyncClient",lambda **kw:REAL_ASYNC_CLIENT(transport=httpx.MockTransport(handler),**kw))
    data=await fetch_country("Brazil")
    assert data["capital"] == ["Brasília"] and data["population"] == 212000000
    assert data["currency"] == ["Brazilian real (BRL)"] and data["languages"] == ["Portuguese"]
    assert data["area"] == 8510000 and data["un_member"] is True

@pytest.mark.asyncio
async def test_unknown_country(monkeypatch):
    async def handler(request): return httpx.Response(404,request=request)
    monkeypatch.setattr(httpx,"AsyncClient",lambda **kw:REAL_ASYNC_CLIENT(transport=httpx.MockTransport(handler),**kw))
    with pytest.raises(CountryAPIError) as e: await fetch_country("Atlantis")
    assert e.value.code == "not_found"

@pytest.mark.asyncio
async def test_api_authentication_error_is_actionable(monkeypatch):
    async def handler(request): return httpx.Response(401,request=request)
    monkeypatch.setenv("REST_COUNTRIES_API_KEY", "")
    from app.config import get_settings
    get_settings.cache_clear()
    monkeypatch.setattr(httpx,"AsyncClient",lambda **kw:REAL_ASYNC_CLIENT(transport=httpx.MockTransport(handler),**kw))
    with pytest.raises(CountryAPIError) as e: await fetch_country("Brazil")
    assert e.value.code == "authentication_error"

@pytest.mark.asyncio
async def test_timeout(monkeypatch):
    async def handler(request): raise httpx.ReadTimeout("timed out",request=request)
    monkeypatch.setattr(httpx,"AsyncClient",lambda **kw:REAL_ASYNC_CLIENT(transport=httpx.MockTransport(handler),**kw))
    with pytest.raises(CountryAPIError) as e: await fetch_country("Timeoutland")
    assert e.value.code == "timeout"

@pytest.mark.asyncio
async def test_ambiguous_matches(monkeypatch):
    async def handler(request): return httpx.Response(200,json=payload("Congo")+payload("Congo"),request=request)
    monkeypatch.setattr(httpx,"AsyncClient",lambda **kw:REAL_ASYNC_CLIENT(transport=httpx.MockTransport(handler),**kw))
    with pytest.raises(CountryAPIError) as e: await fetch_country("Congo")
    assert e.value.code == "ambiguous"

@pytest.mark.asyncio
async def test_mismatched_single_result_is_never_returned(monkeypatch):
    async def handler(request): return httpx.Response(200,json=payload("Canada"),request=request)
    monkeypatch.setattr(httpx,"AsyncClient",lambda **kw:REAL_ASYNC_CLIENT(transport=httpx.MockTransport(handler),**kw))
    with pytest.raises(CountryAPIError) as e: await fetch_country("Brazil")
    assert e.value.code == "not_found"
    assert "No exact country match" in str(e.value)

@pytest.mark.asyncio
async def test_demo_sample_response_is_rejected(monkeypatch):
    async def handler(request): return httpx.Response(200,json={"data":{"_demo":{"message":"Demo response"},"objects":[{"names":{"common":"Canada"}}]}},request=request)
    monkeypatch.setattr(httpx,"AsyncClient",lambda **kw:REAL_ASYNC_CLIENT(transport=httpx.MockTransport(handler),**kw))
    with pytest.raises(CountryAPIError) as e: await fetch_country("Brazil")
    assert e.value.code == "demo_data"

@pytest.mark.asyncio
async def test_upstream_failure(monkeypatch):
    async def handler(request): return httpx.Response(503,request=request)
    monkeypatch.setattr(httpx,"AsyncClient",lambda **kw:REAL_ASYNC_CLIENT(transport=httpx.MockTransport(handler),**kw))
    with pytest.raises(CountryAPIError) as e: await fetch_country("ServiceFailure")
    assert e.value.code == "upstream_error"

@pytest.mark.asyncio
async def test_missing_fields_are_preserved_as_unavailable(monkeypatch):
    async def handler(request): return httpx.Response(200,json=[{"name":{"common":"Noland","official":"Republic of Noland"}}],request=request)
    monkeypatch.setattr(httpx,"AsyncClient",lambda **kw:REAL_ASYNC_CLIENT(transport=httpx.MockTransport(handler),**kw))
    data=await fetch_country("Noland")
    assert data["population"] is None and data["capital"] == []
