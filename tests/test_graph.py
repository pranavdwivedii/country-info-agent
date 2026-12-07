import pytest
from app.agent.graph import country_graph
from app.agent import nodes

@pytest.mark.asyncio
async def test_workflow_runs_distinct_nodes(monkeypatch):
    called=[]
    async def fake(country):
        called.append(country)
        return {"name":"Brazil","capital":["Brasília"],"population":212000000}
    monkeypatch.setattr(nodes,"fetch_country",fake)
    result=await country_graph.ainvoke({"question":"What is the capital and population of Brazil?"})
    assert called == ["Brazil"]
    assert "Brasília" in result["answer"] and "212,000,000" in result["answer"]
    assert result["answer"].startswith("Here you go —")
    assert "Brazil's population is 212,000,000" in result["answer"]
    assert "Source: REST Countries API" in result["answer"]

@pytest.mark.asyncio
async def test_invalid_skips_retrieval(monkeypatch):
    async def fail(_): raise AssertionError("should not retrieve")
    monkeypatch.setattr(nodes,"fetch_country",fail)
    result=await country_graph.ainvoke({"question":"hello"})
    assert not result["valid"] and "supported" in result["answer"]
