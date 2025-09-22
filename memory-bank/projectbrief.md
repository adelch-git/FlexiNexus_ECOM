# Project Brief

**Mission**: Build "Gift Genie", an intelligent shopping assistant that converts natural-language requests into actionable product recommendations.

**Core Objectives**
- Capture user intents in French and map them to a curated product ontology.
- Deliver persuasive, budget-aware suggestions enriched with price, availability, and contextual badges.
- Minimise catalogue integration cost through selective pre-indexing, heavy caching, and targeted refreshes.

**Value Proposition**
- Saves shoppers time when searching for gifts or personal purchases.
- Surfaces tailored gift ideas aligned with persona, occasion, and budget constraints.
- Supports price tracking and restock alerts to keep users informed.

**Scope & Constraints**
- MVP integrates Amazon PA-API; future marketplaces (eBay, Etsy, etc.) are planned but out of scope today.
- Latency targets: <500 ms on warm cache; <2.5 s on cold cache with limited PA-API calls.
- Backend decisions favour deterministic behaviour, cached RAG summaries, and graceful fallbacks when APIs fail.
