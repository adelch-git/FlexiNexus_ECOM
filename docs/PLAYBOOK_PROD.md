# Gift Genie — Playbook Production

Ce document fournit une checklist de déploiement, de supervision et d’alerting pour une mise en production fiable, scalable et sécurisée.

## 1. Pré‑requis & Secrets

- Variables `.env` obligatoires selon plateformes utilisées:
  - Redis: `REDIS_URL`
  - eBay: `EBAY_CLIENT_ID`, `EBAY_CLIENT_SECRET`, `EBAY_ENV=prod`
  - Shopify: `SHOPIFY_SHOP_DOMAIN`, `SHOPIFY_ACCESS_TOKEN`, `SHOPIFY_API_VERSION`, `SHOPIFY_WEBHOOK_SECRET`
  - Amazon (optionnel): `PAAPI_ACCESS_KEY`, `PAAPI_SECRET`, `ASSOCIATE_TAG`, `PAAPI_REGION`, `PAAPI_HOST`
- LLM (optionnel): `LLM_PROVIDER`, `LLM_API_KEY`
- Ne jamais logger les secrets; logs JSON activés.

## 2. Déploiement

- Backend (FastAPI + Uvicorn): Dockerfile fourni
- Compose (dev/POC): `docker compose up --build`
- Production cloud (ex.):
  - Backend en container (ECS, GKE, Cloud Run…)
  - Redis managé (ElastiCache, Memorystore)
  - Frontend Next.js (Vercel) ou container
  - DNS + TLS (Cloudflare/ALB)

## 3. Webhooks Shopify

- Configurer les webhooks: `products/create|update|delete`, `collections/update`
- URL: `https://<domain>/admin/shopify/webhook`
- Vérifier signature HMAC (`SHOPIFY_WEBHOOK_SECRET`) côté backend

## 4. Warm‑up & Bulk

- Scheduler (AScheduler) configure:
  - Warm‑up léger (taxonomie + requêtes saisonnières) peu après le démarrage
  - Bulk Shopify (03:00) pour pré‑charger le catalogue
- Seasonal “Noël boost”: utiliser `/admin/seasonal/bias` pour activer le biais en période ciblée

## 5. Observabilité

- Prometheus: `/metrics` (backend)
  - Principales métriques:
    - `gift_genie_http_requests_total`, `gift_genie_http_request_duration_seconds`
    - `gift_genie_adapter_requests_total`, `gift_genie_adapter_request_duration_seconds`
    - `gift_genie_adapter_rate_limit_hits_total`
    - `gift_genie_adapter_graphql_cost_percent` (Shopify)
    - `gift_genie_adapter_backoff_hits_total` (Shopify)
    - `gift_genie_sla_threshold_ms{type=hot|cold}` (SLA dynamiques)
  - Exporter logs JSON vers stack (ELK/Grafana Loki)
- Metrics‑lite (runtime): `/admin/metrics-lite`
  - Aggregés Redis: req/non‑empty/CTR/p95 globaux & par plateforme (+ p95 5m/1h/24h)

## 6. Alerting (PromQL exemples)

- Burst 429 (Shopify backoff):
  ```promql
  increase(gift_genie_adapter_backoff_hits_total{platform="shopify"}[5m]) > 10
  ```
  Action: réduire la cadence (backoff), vérifier quota GraphQL cost.

- p95 latence suggestions > SLO (cache froid):
  ```promql
  histogram_quantile(0.95, sum(rate(gift_genie_http_request_duration_seconds_bucket{endpoint="/api/v1/suggestions"}[5m])) by (le)) > 2.5
  ```
  Action: vérifier upstream (Shopify/eBay), augmenter pré‑chauffage, valider Redis.

- p95 latence suggestions > SLO (cache chaud):
  ```promql
  histogram_quantile(0.95, sum(rate(gift_genie_http_request_duration_seconds_bucket{endpoint="/api/v1/suggestions"}[5m])) by (le)) > 1.0
  ```

- Taux de réponses vides élevé:
  (via metrics‑lite Redis exposées à Prom si besoin)

## 7. SLO & SLA

- SLO recommandés:
  - p95 < 1s (cache chaud), p95 < 2.5s (cache froid)
  - Uptime 99% avec tolérance API tierces
  - CTR > baseline définie par vertical (suivi via tracking)

## 8. Sécurité

- Variables d’environnement chiffrées côté cloud (Secret Manager)
- Webhooks signés (Shopify), verification stricte
- CORS restrictif en production (origines connues)

## 9. Capacité & Coûts

- Shopify GraphQL “leaky bucket”: surveiller `gift_genie_adapter_graphql_cost_percent`
- Mettre en place une throttling interne si nécessaire (file d’attente async)

## 10. Runbook incident

1. 5xx ou latence > SLO: vérifier Redis / upstream / quotas
2. 429 bursts: activer backoff/toggle seasonal, réduire cadence, rescheduler bulk
3. Catalogue vide: relancer bulk Shopify, vérifier webhooks
4. Webhooks 401: vérifier `SHOPIFY_WEBHOOK_SECRET` & horodatage
- Alerte “SLA drift” si p95 > gift_genie_sla_threshold_ms{type=cold}
  ```promql
  histogram_quantile(0.95, sum(rate(gift_genie_http_request_duration_seconds_bucket{endpoint="/api/v1/suggestions"}[5m])) by (le)) * 1000 
    > on() group_right() gift_genie_sla_threshold_ms{type="cold"}
  ```

## 11. Dashboard Grafana

- Importer `docs/grafana_dashboard.json` (p95, failures par code, cost Shopify, backoff, SLA, services up)

## 12. RAG — Valider un delta jusqu’à promotion

Objectif: Assimiler des facettes candidates (reviews) puis les promouvoir pour influence runtime.

Étapes:
1. Assimiler les facettes depuis le corpus (fixtures ou source branchée):
   - `POST /admin/rag/assimilation?out=ontology/ontology_delta.yml`
   - Résultat: `ontology/ontology_delta.yml` (JSON) avec `candidates[]` (facet, confidence, status=new)
2. Revoir & voter (UI/Admin):
   - Ouvrir `/admin/rag-studio` → liste des facettes avec recherche; bouton Vote & Promote
   - Vote API: `POST /admin/rag/vote?name=<facet>` (Redis)
   - Promotion automatique lorsque `votes >= 3` (seuil par défaut)
3. Promotion manuelle facultative:
   - `POST /admin/rag/promote` body `{"names": ["<facet>"]}`
4. Application runtime (sans redeploy):
   - Le delta est rechargé après assimilation/promotion → facettes promues injectées (keywords_inc) si `DELTA_FACETS_PLATFORMS` contient la plateforme (par défaut: `shopify`)
5. Purge/Reset:
   - `POST /admin/rag/purge` pour remettre le delta à zéro

Bonnes pratiques:
- Partir d’un seuil de promotion conservateur (3–5 votes) avant injection système
- Vérifier l’impact sur p95 & non‑empty rate après promotion
- Migrer régulièrement les facettes promues vers les `mapping.yml` statiques par plateforme
