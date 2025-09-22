# Architecture Overview

## Backend
- **FastAPI** app (`backend/app/main.py`) exposes `/api/v1/suggestions`, `/healthz`, and optional admin endpoints.
- **Telemetry** (`telemetry.py`) adds JSON logging, request IDs, and timing metrics per request.
- **LLM client** (`services/llm_client.py`) extracts structured slots with strict JSON or falls back to heuristic parsing.
- **Ontology service** merges handcrafted `ontology/*.yml` with generated Amazon metadata to produce browse nodes, include/exclude keywords, and persona policies.
- **PA-API client** (`services/paapi_client.py`) performs signed SearchItems calls (AWS SigV4), handles retries, pagination, affiliate links, and caches responses (Redis + in-memory TTL).
- **Suggestion router** orchestrates natural-language input -> slots -> ontology mapping -> PA-API search -> quality gate -> scoring.
- **Caching** uses Redis for PA-API responses and final suggestions, with local TTL caches as a fallback.

## Frontend
- Next.js client (`frontend/app/page.js`) consumes the API, displays Prime/Senior/Sous budget badges, short bullets, timings, and user-friendly error messages.
- Global styles (`globals.css`) tidy cards, thumbnails, and hint messaging.
- API client (`frontend/lib/api.js`) respects `NEXT_PUBLIC_API_BASE_URL` and normalises API errors.

## Data & Generation
- `ontology/` holds the curated semantic layer (`concepts.yml`, `mapping.yml`).
- `generated/` stores Amazon-derived categories, keywords, and attribute hints regenerated via `/admin/rebuild-generated` when `ENABLE_ADMIN=true`.
- Fixtures (`fixtures/products_sample.json`) back the simulation mode for local development and tests.

## Testing
- Pytest suite covers keyword helpers, PA-API client signature/mapping, and suggestions end-to-end with deterministic fixtures.
- Health and behaviour checks ensure under-budget badges, persona handling, and timing metadata are returned.
