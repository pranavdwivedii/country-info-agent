# 3–5 minute walkthrough script

## Before recording

Terminal: `source .venv/bin/activate && uvicorn app.main:app --reload`. Open `http://localhost:8000`. Set a REST Countries account key in `.env` for live lookup; deterministic intent fallback works without an OpenAI key.

## Script and actions (about four minutes)

**0:00–0:25 — Intro.** “This is Country Intelligence AI, an assistant that answers natural-language questions using country data from REST Countries. Factual values come from the API, not model memory.” Show the landing page and prompt cards.

**0:25–0:55 — Stack and architecture.** “The backend is Python 3.11, FastAPI, Pydantic, HTTPX, and LangGraph. The frontend is plain HTML, CSS, and JavaScript. The browser calls `/chat`; the graph handles intent, validation, retrieval, and grounded response rendering.” Show the README diagrams.

**0:55–1:35 — Why LangGraph and stages.** “LangGraph gives us typed per-request state and conditional routing. Invalid questions stop before network access. Retrieval errors get a friendly response. The stages are intent extraction, country lookup and normalization, then synthesis from selected fields. OpenAI can extract structured intent, or deterministic fallback works without a key. Final rendering is deterministic, so an LLM cannot add unsupported facts.”

**1:35–2:40 — Live questions.** Enter **“What is the population of Germany?”** and point out number formatting and source. Enter **“What currency does Japan use?”** and show the currency code. Enter **“What is the capital and population of Brazil?”** and show multiple fields together.

**2:40–3:05 — Complete and invalid questions.** Enter **“Give me complete information about Canada.”** Explain that all supported fields are requested and source-missing values are marked unavailable. Then enter **“What is the population of Atlantis?”** to show the not-found message.

**3:05–3:35 — Error handling and production.** “The client has timeouts, bounded exponential retries for transient errors, response validation, exact country matching, and a small TTL cache. Public errors do not expose stack traces. The app is stateless, has a health route, and the Docker image honors the hosting platform port.” Optionally show `/docs` and `/health`.

**3:35–4:00 — Limitations and close.** “This version supports one country per query and depends on REST Countries coverage. The cache is process-local; a public high-volume deployment should add platform rate limiting. The current REST Countries API requires an account key for real data; its demo mode returns sample data and the app rejects it. The project includes mocked tests and Docker and Render config.”

## Optional terminal/API demo

```bash
curl http://localhost:8000/health
curl -X POST http://localhost:8000/chat -H 'Content-Type: application/json' \\
  -d '{"question":"What is the population of Germany?"}'
pytest -q
```

No recording is included; this is the ready-to-follow script.
