# Product Context

## Users & Needs
- Time-constrained shoppers seeking quick product shortlists.
- Gift givers needing personalised ideas based on recipient interests and occasions.
- Power users monitoring price drops or restock events on specific items.

## Experience Goals
- Accept natural French requests (typed or voice) and respond with 3-5 high quality options.
- Explain why each recommendation fits (persona, budget, occasion) with concise rationale bullets.
- Expose real-time price/stock when possible and clearly flag stale data when APIs fail.
- Provide seasonal packaging tips, premium variants, and budget-friendly alternatives.

## Functional Highlights
- Slot extraction via LLM + ontology mapping to shrink the candidate set before querying PA-API.
- RAG summaries over cached product metadata to justify picks without extra API calls.
- Price/watchlist features that trigger alerts when thresholds are hit or items return to stock.
- Admin warm-up endpoint to preheat caches for priority concepts.

## Future Opportunities
- Expand ontology per marketplace and ingest partner feeds beyond Amazon.
- Personalisation via saved personas, wishlists, and seasonal campaigns.
- Deeper voice assistant flow with cloud STT/TTS when browser limits are hit.
