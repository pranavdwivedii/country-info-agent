import pytest
from app.agent.intent import extract_intent

@pytest.mark.parametrize("question,country,fields", [
    ("What is the population of Germany?", "Germany", ["population"]),
    ("What currency does Japan use?", "Japan", ["currency"]),
    ("What is the capital and population of Brazil?", "Brazil", ["capital", "population"]),
    ("Tell me the official languages of India", "India", ["languages"]),
])
def test_field_extraction(question,country,fields,monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "")
    intent, mode=extract_intent(question)
    assert mode == "fallback"
    assert intent.country == country
    assert set(fields) <= set(intent.requested_fields)

def test_all_information(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "")
    intent,_=extract_intent("Give me complete information about Canada")
    assert intent.all_fields and len(intent.requested_fields) == 20

def test_empty_input(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "")
    intent,_=extract_intent("   ")
    assert not intent.is_valid
