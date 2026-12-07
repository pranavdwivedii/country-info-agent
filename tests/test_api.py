import httpx, pytest
from app.main import app
from app.agent import nodes

@pytest.mark.asyncio
async def test_health_and_chat(monkeypatch):
    async def fake(country): return {"name":"Germany","population":83000000}
    monkeypatch.setattr(nodes,"fetch_country",fake)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url="http://test") as client:
        health=await client.get("/health")
        response=await client.post("/chat",json={"question":"What is the population of Germany?"})
    assert health.status_code == 200 and health.json()["status"] == "ok"
    body=response.json()
    assert body["success"] and body["country"] == "Germany" and "83,000,000" in body["answer"]

@pytest.mark.asyncio
async def test_blank_question():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url="http://test") as client:
        response=await client.post("/chat",json={"question":"   "})
    assert response.status_code == 422
