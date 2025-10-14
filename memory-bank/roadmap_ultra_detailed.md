# 🗺️ ROADMAP ULTRA-DÉTAILLÉE - VISION 2.0

**Date**: 2025-10-03  
**Status**: Alignement Vision Complété  
**Objectif**: Première plateforme Zero-Config + Marketplace + Benchmarking IA

---

## 📊 VUE D'ENSEMBLE

### État Actuel: **85% Aligné**
```
✅ COMPLÉTÉ (Phase 1-2):
├─ Zero-Config Pipeline (7 stages, <15min)
├─ Domain Intelligence (Heuristic + Consensus)
├─ Enhanced Adapter Generator (semantic enrichment)
├─ E-commerce Focus (eBay + Shopify)
├─ RAG System (Qdrant + embeddings)
├─ Learning-to-Rank (LightGBM)
├─ ML Domain Classifier (BERT + ONNX)
└─ Feedback System (Redis + analytics)

❌ À FAIRE (Phase 3-7):
├─ Benchmarking Automatisé (TestRunner)
├─ Métriques Sémantiques Formelles (Precision@semantic)
├─ Gate de Promotion (seuils 97%/8%)
├─ KB Governance Stricte (TTL, provenance)
├─ E-commerce Complet (Mirakl, PrestaShop, Amazon)
├─ Marketplace Adapters/Ontologies
└─ Whitepaper Benchmarked
```

---

## 🎯 PHASE 3: BENCHMARKING & CRÉDIBILITÉ
**Durée**: 2 semaines  
**Priorité**: **P0 - CRITIQUE** ⚠️  
**Impact**: BLOQUANT pour crédibilité industrielle

### Objectifs
1. Atteindre **97%+ Precision@semantic** mesurée
2. Maintenir **<8% Abstention**
3. Automatiser benchmarking multi-API
4. Intégrer TestRunner dans pipeline

### SEMAINE 1: Infrastructure de Test

#### Jour 1-2: SemanticMetrics Module
**Tâches**:
- [  ] Créer `app/core/metrics/semantic_metrics.py`
- [  ] Implémenter `compute_precision_recall_semantic(gold, pred)`
- [  ] Implémenter `compute_unknown_rate(pred)`
- [  ] Implémenter `compute_abstain_rate(pred)`
- [  ] Format JSON: `{resource: {Entity: {fields: {}, unknown: [], abstain: []}}}`
- [  ] Tests unitaires (>90% coverage)
- [  ] Prometheus metrics integration

**Livrables**:
```python
@dataclass
class SemanticMetrics:
    precision: float          # TP / (TP + FP)
    recall: float            # TP / (TP + FN)
    f1: float                # 2 * P * R / (P + R)
    unknown_rate: float      # unknown / total
    abstain_rate: float      # abstain / total
    support: int             # total gold fields

def compute_semantic_metrics(gold_path: Path, pred_path: Path) -> SemanticMetrics
```

**Tests**:
- Test precision perfect (1.0)
- Test precision avec erreurs
- Test recall calculation
- Test unknown/abstain rates
- Test edge cases (empty, all wrong)

#### Jour 3-4: TestRunner Integration
**Tâches**:
- [  ] Installer Dredd: `npm i -g dredd`
- [  ] Installer Schemathesis: `pip install schemathesis`
- [  ] Créer `app/core/testing/test_runner.py` (400+ lignes)
- [  ] Implémenter `run_dredd()` (doc-parité OpenAPI)
- [  ] Implémenter `run_schemathesis()` (génération de cas)
- [  ] Optionnel: `run_restler()` (fuzz stateful)
- [  ] Export JUnit XML + Prometheus
- [  ] Integration tests

**Livrables**:
```python
@dataclass
class ToolResult:
    name: str              # "dredd", "schemathesis", "restler"
    available: bool        # Tool in PATH?
    executed: bool         # Did we run it?
    success: bool          # Did it pass?
    details: Dict[str, Any]

def run_dredd(spec: Path, base_url: str, out_dir: Path) -> ToolResult
def run_schemathesis(spec: Path, base_url: str, out_dir: Path) -> ToolResult
def run_restler(spec: Path, base_url: str, out_dir: Path) -> ToolResult  # Optional
```

**Tests**:
- Test avec spec OpenAPI valide
- Test avec API mock
- Test failure scenarios
- Test artifacts generation

#### Jour 5: Promotion Gate System
**Tâches**:
- [  ] Créer `app/core/testing/promotion_gate.py`
- [  ] Implémenter `decide_promotion(metrics, dredd_ok, schema_ok, thresholds)`
- [  ] Thresholds configurables (env vars)
- [  ] Output `promotion_decision.json`
- [  ] Intégrer dans `PipelineOrchestrator` (stage 10)
- [  ] Tests unitaires

**Livrables**:
```python
def decide_promotion(
    metrics: SemanticMetrics,
    dredd_ok: bool,
    schema_ok: bool,
    thresholds: Dict[str, float]
) -> Tuple[bool, str]:
    """
    Returns (promote: bool, reason: str)
    
    Policy:
    - Dredd MUST pass
    - Schemathesis MUST pass
    - Precision MUST be >= threshold (default 0.97)
    - Abstention MUST be <= threshold (default 0.08)
    """

# promotion_decision.json
{
  "promote": true,
  "reason": "ok",
  "thresholds": {"precision": 0.97, "abstain": 0.08},
  "metrics": {...},
  "tools": {...}
}
```

**Tests**:
- Test promotion success (all pass)
- Test promotion failure (dredd)
- Test promotion failure (precision)
- Test promotion failure (abstention)

### SEMAINE 2: Corpus & Benchmarks

#### Jour 6-7: Corpus Gold
**Tâches**:
- [  ] Créer `benchmarks/gold/gold_shopify.json`
- [  ] Créer `benchmarks/gold/gold_ebay.json`
- [  ] Créer `benchmarks/gold/gold_mirakl.json` (si intégré)
- [  ] Documenter format gold (README.md)
- [  ] Valider corpus (coverage, qualité)
- [  ] Versionner corpus (git)

**Format Gold** (exemple Shopify Product):
```json
{
  "resource": {
    "Product": {
      "fields": {
        "title": "title",                    // API field → semantic
        "body_html": "description",
        "variants[].price": "price",
        "variants[].sku": "sku",
        "vendor": "brand",
        "product_type": "category",
        "images[].src": "image_url",
        "status": "status"
      },
      "unknown": ["template_suffix"],        // Fields we don't know
      "abstain": ["tags"]                    // Fields we abstain on
    },
    "Order": {
      "fields": {...},
      "unknown": [...],
      "abstain": [...]
    }
  }
}
```

**Livrables**:
- `gold_shopify.json` (Product + Order + Variant)
- `gold_ebay.json` (ItemSummary + Search)
- `gold_mirakl.json` (Product + Offer) (si temps)
- `README.md` (format documentation)

#### Jour 8-9: Automated Benchmark Suite
**Tâches**:
- [  ] Créer `benchmarks/bench_runner.py`
- [  ] Automated run sur corpus
- [  ] GitHub Actions workflow `.github/workflows/api-bench.yml`
- [  ] Results aggregation (JSON + CSV)
- [  ] Dashboard Grafana (template)
- [  ] Documentation

**Workflow GitHub Actions**:
```yaml
name: API Benchmark
on: [push, workflow_dispatch]
jobs:
  bench:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: '3.11' }
      - run: pip install -r requirements.txt
      - run: npm i -g dredd
      - run: python benchmarks/bench_runner.py --all
      - uses: actions/upload-artifact@v4
        with:
          name: bench-results
          path: benchmarks/results/
```

**Livrables**:
- `bench_runner.py` (orchestration)
- GitHub Actions workflow
- Grafana dashboard JSON
- Documentation

#### Jour 10: Validation & Tuning
**Tâches**:
- [  ] Run benchmarks sur 3 APIs
- [  ] Analyser résultats (precision, recall, abstention)
- [  ] Tuner seuils si besoin (confidence thresholds)
- [  ] Documenter métriques finales
- [  ] Créer rapport benchmark
- [  ] Update README avec résultats

**Métriques Cibles**:
- Precision@semantic: **≥97%**
- Recall@semantic: **≥95%**
- Abstention: **≤8%**
- Unknown: **≤5%**
- F1: **≥0.96**

**Livrables**:
- Rapport benchmark (MD + JSON)
- Métriques finales documentées
- Seuils optimisés configurés
- Tests passing avec vraies métriques

---

## 🎯 PHASE 4: E-COMMERCE COMPLETENESS
**Durée**: 2 semaines  
**Priorité**: **P1 - ÉLEVÉ**  
**Impact**: Demo wow factor pour clients

### Objectifs
1. Intégrer 4 plateformes e-commerce majeures
2. Démontrer sync cross-canal
3. Documenter use cases retailer omnicanal

### SEMAINE 1: Mirakl + Amazon

#### Jour 1-3: Mirakl Integration
**Tâches**:
- [  ] API Discovery: Mirakl API v3 (REST)
- [  ] Zero-config integration via `/api/v2/zero-config/integrate`
- [  ] Ontology generation (concepts.yml)
- [  ] Adapter generation (mirakl_adapter.py)
- [  ] Tests Dredd + Schemathesis
- [  ] Benchmark metrics (gold_mirakl.json)
- [  ] Documentation

**Endpoints Clés Mirakl**:
- GET /products (liste produits)
- GET /offers (offres marchands)
- POST /products (création)
- PUT /products/{id} (mise à jour)
- GET /orders (commandes)

**Livrables**:
- `app/adapters/mirakl/adapter.py`
- `ontology/mirakl/concepts.yml`
- `benchmarks/gold/gold_mirakl.json`
- Tests passing
- Metrics: precision ≥97%, abstention ≤8%

#### Jour 4-5: Amazon SP-API Integration
**Tâches**:
- [  ] API Discovery: Amazon Selling Partner API
- [  ] OAuth2 authentication setup
- [  ] Zero-config integration
- [  ] Ontology generation
- [  ] Adapter generation (amazon_sp_adapter.py)
- [  ] Tests + Benchmark
- [  ] Documentation

**Endpoints Clés Amazon SP-API**:
- GET /catalog/v0/items (catalogue)
- GET /listings/v1/items (listings)
- POST /listings/v1/items (création)
- GET /orders/v0/orders (commandes)
- GET /products/pricing/v0/price (prix)

**Livrables**:
- `app/adapters/amazon_sp/adapter.py`
- `ontology/amazon_sp/concepts.yml`
- `benchmarks/gold/gold_amazon_sp.json`
- Tests passing
- Metrics: precision ≥97%

### SEMAINE 2: PrestaShop + Demo

#### Jour 6-7: PrestaShop Integration
**Tâches**:
- [  ] API Discovery: PrestaShop WebService API
- [  ] XML parsing support
- [  ] Zero-config integration
- [  ] Ontology generation
- [  ] Adapter generation (prestashop_adapter.py)
- [  ] Tests + Benchmark
- [  ] Documentation

**Endpoints Clés PrestaShop**:
- GET /api/products (XML)
- POST /api/products
- PUT /api/products/{id}
- GET /api/orders
- GET /api/categories

**Livrables**:
- `app/adapters/prestashop/adapter.py`
- `ontology/prestashop/concepts.yml`
- `benchmarks/gold/gold_prestashop.json`
- Tests passing
- XML parser support

#### Jour 8-10: Demo Omnicanal Complète
**Tâches**:
- [  ] Use case documentation: "Retailer Omnicanal 2025"
- [  ] Démo sync Shopify → Mirakl (produits)
- [  ] Démo sync PrestaShop → Amazon (catalogue)
- [  ] Cross-platform search sémantique
- [  ] Dashboard monitoring multi-canal
- [  ] Video demo (3-5 min screencast)
- [  ] Blog post technique

**Use Case Documenté**:
```markdown
# Use Case: Retailer Omnicanal

## Contexte
Retailer mid-size vend sur:
- Shopify (boutique principale)
- Mirakl (Galeries Lafayette, Fnac)
- Amazon (marketplace tier 1)
- PrestaShop (site propriétaire)

## Problèmes
- Formats différents par canal
- Duplication manuelle
- Erreurs de mapping fréquentes
- Temps énorme pour ajouter nouveau canal

## Solution Gift Genie
1. Zero-config integration des 4 APIs (<1h total)
2. Ontologie unifiée cross-canal
3. Sync automatique bidirectionnel
4. Search sémantique multi-plateforme

## Résultats
- Time-to-market nouveau canal: <1h (vs 2 semaines avant)
- Erreurs mapping: -95%
- Couverture catalogue: 100%
- ROI: 10x en 3 mois
```

**Livrables**:
- Documentation use case (MD)
- Code demo sync cross-canal
- Dashboard multi-canal
- Video demo (YouTube unlisted)
- Blog post

---

## 🎯 PHASE 5: KB GOVERNANCE
**Durée**: 1 semaine  
**Priorité**: **P2 - MOYEN**  
**Impact**: Robustesse long-terme

### Jour 1-2: Provenance & TTL
**Tâches**:
- [  ] Ajouter `KnowledgeEntry.provenance`
- [  ] Fields: api_fingerprint, version, timestamp, sources[]
- [  ] Ajouter `KnowledgeEntry.ttl` (datetime)
- [  ] Auto-cleanup expired entries (cron job)
- [  ] Tests

**Modèle**:
```python
@dataclass
class Provenance:
    api_fingerprint: str        # hash(api_url + version)
    api_version: str            # "v1", "v2", etc.
    discovered_at: datetime
    sources: List[str]          # ["deterministic", "heuristic", "llm"]
    confidence_sources: Dict[str, float]  # source → confidence

@dataclass
class KnowledgeEntry:
    # ... existing fields ...
    provenance: Provenance
    ttl: datetime               # expiration
    refresh_count: int = 0      # how many times refreshed
```

### Jour 3-4: Source Weight Calibration
**Tâches**:
- [  ] Créer `app/core/intelligence/calibrator.py`
- [  ] Implémenter Beta distribution tracking
- [  ] Online learning from success/failure
- [  ] Auto-adjust weights
- [  ] Persistence (Redis)
- [  ] Tests

**Modèle**:
```python
@dataclass
class SourceWeightCalibrator:
    weights: Dict[str, Beta]    # source → Beta(α, β)
    
    def record_success(self, source: str):
        """Increment α for source."""
        self.weights[source].α += 1
    
    def record_failure(self, source: str):
        """Increment β for source."""
        self.weights[source].β += 1
    
    def get_weight(self, source: str) -> float:
        """Get current weight (mean of Beta)."""
        return self.weights[source].mean()
```

### Jour 5: Abstention Policy Formalization
**Tâches**:
- [  ] Formaliser policy: `abstain if margin(top2) < Δ`
- [  ] Configurable threshold Δ (env var)
- [  ] Metrics tracking (abstention reasons)
- [  ] Dashboard Grafana
- [  ] Documentation
- [  ] Tests

**Policy**:
```python
def should_abstain(
    matches: List[Tuple[str, float]],
    threshold_delta: float = 0.15
) -> bool:
    """
    Abstain if margin between top-2 matches is < Δ.
    
    Example:
    - matches = [("price", 0.88), ("cost", 0.85)]
    - margin = 0.88 - 0.85 = 0.03
    - if 0.03 < 0.15 → ABSTAIN (ambiguous)
    """
    if len(matches) < 2:
        return False
    
    top1_conf = matches[0][1]
    top2_conf = matches[1][1]
    margin = top1_conf - top2_conf
    
    return margin < threshold_delta
```

---

## 🎯 PHASE 6: MARKETPLACE MVP
**Durée**: 2 semaines (POST-MVP)  
**Priorité**: **P3 - MOYEN-ÉLEVÉ**  
**Impact**: Différenciation marché, effet réseau

### SEMAINE 1: Backend API
- [  ] POST /marketplace/adapters (publish)
- [  ] GET /marketplace/adapters (discover, search, filter)
- [  ] GET /marketplace/adapters/{id} (download)
- [  ] Adapter metadata model
- [  ] Storage S3/MinIO
- [  ] Tests API

### SEMAINE 2: Frontend + Analytics
- [  ] UI Catalogue adapters (React)
- [  ] Search & filter (Meilisearch)
- [  ] Adapter detail page
- [  ] Download/install flow
- [  ] Analytics dashboard
- [  ] Documentation

---

## 🎯 PHASE 7: WHITEPAPER
**Durée**: 2 semaines (POST-MVP)  
**Priorité**: **P4 - ÉLEVÉ** (crédibilité)  
**Impact**: Marketing B2B/Enterprise

### SEMAINE 1: Protocole & Benchmarks
- [  ] Protocole d'évaluation formel
- [  ] Corpus gold (3+ APIs)
- [  ] Runs automatisés
- [  ] Résultats collectés
- [  ] Comparaison baselines

### SEMAINE 2: Rédaction & Publication
- [  ] Whitepaper 8-12 pages (LaTeX ou MD)
- [  ] Architecture, méthodologie, résultats
- [  ] Graphs, tables (matplotlib/seaborn)
- [  ] Publication site web
- [  ] Blog post marketing
- [  ] Optionnel: arXiv submission

---

## 📊 MÉTRIQUES DE SUCCÈS GLOBALES

### Performance Technique
- Zero-Config Integration: **<15 min** ✅
- Precision@semantic: **≥97%** 🎯
- Recall@semantic: **≥95%** 🎯
- Abstention: **≤8%** 🎯
- Latency P95: **<2.5s** ✅

### Business
- Plateformes e-commerce intégrées: **5+** (Shopify, eBay, Mirakl, Amazon, PrestaShop)
- Adapters marketplace: **10+** publiés
- Precision moyenne corpus: **>97%**
- NPS: **>70**

### Crédibilité
- Whitepaper publié: ✅
- Benchmarks publics: ✅
- Comparaison baselines: ✅
- GitHub stars: **>1000**

---

**Roadmap mise à jour**: 2025-10-03  
**Par**: AI CTO (Mode PLAN)  
**Prochaine Phase**: Phase 3 - Benchmarking (P0)

