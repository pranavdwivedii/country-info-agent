# Country Intelligence AI

A stateless country information assistant that retrieves records from the public REST Countries API and answers with source attribution. Deterministic fallback mode works without an LLM key.

## Problem and architecture

REST Countries is the sole source of country facts; neither model nor fallback invents values. LangGraph keeps extraction, validation, retrieval, and response rendering independently testable.

```mermaid
flowchart LR
  Browser --> FastAPI --> Graph[LangGraph StateGraph]
  Graph --> Intent[Intent extraction]
  Graph --> Validate[Input validation]
  Graph --> Retrieve[REST Countries client]
  Retrieve --> Mapper[Normalized country model] --> Synthesis[Grounded synthesis]
  Synthesis --> FastAPI --> Browser
  LLM[Optional OpenAI] -. structured intent only .-> Intent
```

```mermaid
flowchart TD
  Start([START]) --> I[Intent identification] --> V[Validate country and fields]
  V -->|invalid| End([END with guidance])
  V -->|valid| R[Retrieve country record] --> S[Synthesize from normalized data] --> End
```

### Why LangGraph

LangGraph provides explicit typed shared state and conditional routing. Invalid requests stop before network access; retrieval errors take a controlled answer path; stages can be inspected and tested independently. One prompt would blend extraction and factual answering, making unsupported claims and error handling harder to constrain.

### Graph stages

1. **Intent identification** returns a Pydantic `CountryIntent` with country, requested fields, all-fields flag, validity, and guidance. OpenAI structured output is optional and extracts intent only; fallback works without it.
2. **Validation and retrieval** rejects missing/unsupported intent, then searches `/countries/v5/name?q={country}` with a bearer token, timeout, bounded retries, exact-name matching, normalization, and bounded in-memory TTL caching. The old unauthenticated v3.1 endpoint now redirects to a deprecation payload. The current API's public demo token returns sample payloads, so the app detects and rejects those responses instead of presenting them as live country facts. Configure an account API key for real lookups.
3. **Synthesis** renders only requested values from normalized API data. Missing values are labeled unavailable; numbers are formatted; every answer cites the source. Rendering is deterministic so provider prose cannot add facts.

## Stack and layout

Python 3.11+, FastAPI, Pydantic Settings, LangGraph, optional LangChain OpenAI integration, HTTPX, and plain HTML/CSS/JavaScript. No database, embeddings, or vector store.

```text
app/agent/       graph, typed state, intent extraction, nodes
app/api/         request/response schemas and routes
app/services/    country normalization and grounded formatting
app/tools/       REST Countries HTTP client
app/static/      responsive browser interface
app/config.py    environment-backed settings
tests/           isolated pytest suite with mocked HTTP
```

## Run locally

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
# Optional: set LLM_API_KEY in .env for provider-backed intent extraction.
uvicorn app.main:app --reload
```

Open http://localhost:8000; interactive API docs are at `/docs`.

### Configuration

See `.env.example`: `LLM_PROVIDER`, `LLM_API_KEY`, `LLM_MODEL`, `REST_COUNTRIES_BASE_URL`, `REST_COUNTRIES_API_KEY`, `API_TIMEOUT`, retry settings, cache settings, `APP_ENV`, and optional comma-separated `CORS_ORIGINS`. Set `REST_COUNTRIES_API_KEY` to an account key; the public demo response is intentionally rejected because it contains sample data. Never commit `.env`.

### API

`GET /health` returns service status, environment, and active intent mode.

`POST /chat` request:

```json
{"question":"What is the population of Germany?"}
```

Response:

```json
{"success":true,"question":"What is the population of Germany?","country":"Germany","requested_fields":["population"],"answer":"Here you go — Germany's population is 83,000,000.\n\nSource: REST Countries API","source":"REST Countries API","mode":"fallback","error":null}
```

Try population of Germany, currency in Japan, capital and population of Brazil, official languages of India, or complete information about Canada. One country per question is supported. Unsupported requests receive guidance; ambiguous matches ask for specificity.

## Errors and production decisions

404, 429, upstream failures, timeouts, malformed payloads, empty results, and network errors become concise user-facing errors. Retries use capped exponential backoff for transient failures. A bounded process-local TTL cache reduces repeat calls. The API is stateless and shares a compiled graph; each request has independent graph state. The HTTP client currently has per-call lifecycle for simple cleanup. Higher throughput can use a lifespan-managed client, platform rate limiting, and external observability.

The optional LLM affects structured intent extraction only. Provider failure falls back to deterministic extraction. User input is treated as data; no tools beyond country lookup are exposed. Logs avoid secrets and question contents. CORS is off unless explicitly configured. `/health` is suitable for hosting checks.

## Tests

```bash
python -m pytest -q
```

Mocked tests cover intent extraction, multiple fields, all-fields intent, invalid input, missing fields, unknown records, timeouts, ambiguous records, v5 and legacy payload mapping, graph traversal, and FastAPI routes. No live API or key is needed for tests.

## Docker and Render

```bash
docker build -t country-information-ai-agent .
docker run --rm -p 8000:8000 country-information-ai-agent
```

The container binds to `0.0.0.0` and honors platform `PORT`. `render.yaml` defines a Docker web service and `/health` check. Push this repository to GitHub, create a Render Blueprint from the repository, and set `REST_COUNTRIES_API_KEY` to your REST Countries account key. Set `LLM_API_KEY` only if provider-backed intent extraction is desired. Free plan availability can change; verify current Render options at deployment.

## Vercel

Vercel supports FastAPI through its Python runtime. This project includes `vercel.json`, pins the supported Python runtime in `.python-version`, and includes the frontend static directory in the function bundle. Add `REST_COUNTRIES_API_KEY` (and optionally `LLM_API_KEY`) in Vercel Project Settings before deployment. With Vercel CLI installed and authenticated, run:

```bash
vercel
vercel --prod
```

Alternatively, import the GitHub repository in Vercel and configure the same environment variables. Vercel's Python runtime is currently documented as beta; confirm plan and function limits before production use.

## Limitations and trade-offs

- One country per question; multi-country comparison needs expanded intent/state.
- REST Countries is the source of record and may omit fields or update with delay.
- Deterministic extraction handles common natural phrasing, not every formulation.
- In-memory cache is process-local and lost on restart.
- Authentication and distributed rate limiting are not included; configure platform protections before high-volume public use.
