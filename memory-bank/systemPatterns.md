# System Patterns

## Backend Flow
1. POST /api/v1/suggestions accepts natural-language queries.
2. services.llm_client extracts structured slots; ontology service maps them to categories, keywords, and policies.
3. services.paapi_client executes signed Amazon PA-API searches with retries and pagination.
4. Quality gates and scoring prune candidates before returning a ranked response payload.

## Data Strategy
- Ontology YAML plus generated Amazon metadata define browse nodes and filter rules per concept.
- Redis stores pre-indexed product metadata; local TTL caches provide fallback when Redis is unavailable.
- Volatile data (price, stock) is fetched on demand via GetItems to avoid stale values.
- RAG summaries are pre-computed and cached to minimise per-request latency.

## Supporting Services
- utils.cache.TTLCache provides thread-safe in-memory caching with TTL semantics.
- Telemetry middleware injects request IDs and structured timing metrics into logs.
- Admin preheat endpoint triggers background cache population for hot concepts.

## Frontend Interaction
- Next.js app consumes the FastAPI endpoint, renders product cards with badges, and displays timing metrics.
- Voice demo (frontend/app/voice/page.js) leverages Web Speech API for speech-to-text and integrates live pricing.
- API client normalises errors and respects NEXT_PUBLIC_API_BASE_URL for environment flexibility.

## Reliability Patterns
- Aggressive cache hit strategy (>60% after warm-up) to stay within API quotas.
- Graceful degradation: if PA-API fails, serve cached data with explicit freshness notices.
- Scheduled jobs (external) refresh caches overnight to keep catalogues relevant.
