# Tech Context

## Stack
- Backend: Python 3 + FastAPI located in curateur-cadeaux/backend/app.
- Frontend: Next.js (React) under frontend/ with API client in frontend/lib/api.js.
- Data: Ontology YAML files plus generated Amazon metadata and sample fixtures.
- Caching: Redis (primary) with in-memory TTL fallback; optional RAG summaries cached on disk/Redis.

## Tooling & Commands
- Backend setup: python -m pip install -r curateur-cadeaux/backend/requirements.txt
- Run API: uvicorn app.main:app --reload --port 8000 (run from backend root).
- Frontend setup: cd frontend && npm install && npm run dev (uses NEXT_PUBLIC_API_BASE_URL).
- Tests: python -m pip install -r requirements.txt && python -m pytest -q
- Docker: docker build -t gift-genie-backend -f Dockerfile . && docker run -p 8000:8000 gift-genie-backend

## Configuration
- Environment variables stored in .env (LLM_PROVIDER, LLM_API_KEY, AMAZON keys, ONTOLOGY_DIR, Redis URL).
- ENABLE_ADMIN toggles admin routes; PREHEAT_CONCEPTS and PREHEAT_TOP_N control cache warm-up breadth.
- Frontend consumes NEXT_PUBLIC_API_BASE_URL; defaults to http://localhost:8000.

## Dependencies & Integrations
- Amazon PA-API for catalogue search and pricing.
- LLM provider (configurable) for slot extraction and text generation.
- Redis required for best performance; local TTL cache allows degraded operation.
- Optional speech features rely on Web Speech API; production may need third-party STT/TTS.

## Constraints & Considerations
- Keep cache hit rate high to respect PA-API quotas and latency targets.
- Ensure secrets (.env) are not committed; production should lock down CORS origins.
- Tests rely on deterministic fixtures; avoid network calls during pytest runs.
