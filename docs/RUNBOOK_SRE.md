# Gift Genie SRE Runbook

## Blue/Green Ontology (vN -> vN+1)

1. Build vN+1
   - POST `/admin/ontology/build?platform=ebay&out=ontology/ebay/v0.2&dry_run=false`
2. Validate empirique (enable REAL)
   - `.env: VALIDATION_EMPIRICAL_REAL=true`
   - POST `/admin/ontology/validate?platform=ebay&version=v0.2`
   - Check dashboard `/admin/dashboards`: coverage ≥85%, P@3 ≥60%, p95 ok.
3. Preheat
   - POST `/admin/preheat?platform=ebay&concepts=...&top_n=...`
4. Promote (10% sticky - via router/ingress; backend ready for LLM invalidation)
   - POST `/admin/ontology/version/promote?platform=ebay&version=v0.2`
   - LLM cache namespace invalidated automatically.
5. Monitor
   - Prometheus SLO gauges: `giftgenie_slo_status{...}`
   - Grafana dashboards (p95/CTR burn rate)
6. Rollback
   - POST `/admin/ontology/version/promote?platform=ebay&version=v0.1`

## Pruner Apply
1. POST `/admin/pruner/build?platform=ebay&write=true&apply_status=true`
2. Review audit log `admin_audit.log`
3. Monitor concepts stats and ensure no oscillations

## LLM Cache
 - Keys include version and a Redis token; version promote increments token.
 - TTL ~ 30 min in prod (`LLM_CACHE_TTL_SECONDS`).

## Backups
 - Redis: enable AOF + snapshots
 - Ontology: keep versioned folders; store in immutable object storage

## Load/Capacity Test
 - Target: 200 RPS warm suggestions
 - Constraints: p95 ≤ 500–700ms, adapter error <1%
 - If breached: increase preheat, adjust TTLs, reduce page_size, optimize adapter calls.

