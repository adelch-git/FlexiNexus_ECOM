# Engine Architecture - Universal Decision Engine

**Version**: 2.0.0  
**Last Updated**: 2025-10-01  
**Status**: Production

---

## Overview

Le système Gift Genie utilise une architecture d'**engines spécialisés** orchestrés par un **engine universel principal**.

Cette documentation clarifie la hiérarchie, les responsabilités, et l'usage de chaque engine.

---

## Engine Hierarchy

```
┌─────────────────────────────────────────────────────────────┐
│           UniversalDecisionEngine (Master)                  │
│                  [app/core/universal_engine.py]             │
│                                                              │
│  Universal orchestrator for ALL domains                      │
│  - Domain detection                                         │
│  - Schema inference                                         │
│  - Query understanding                                      │
│  - Universal retrieval                                      │
│  - Universal ranking                                        │
│  - Explainability                                           │
└─────────────────────────────────────────────────────────────┘
                            │
          ┌─────────────────┴─────────────────┐
          │                                   │
          v                                   v
┌──────────────────────┐        ┌──────────────────────────┐
│  Core Sub-Engines    │        │  Specialized Engines      │
│  (Used by Universal) │        │  (Can be used standalone) │
├──────────────────────┤        ├──────────────────────────┤
│ • DomainDetector     │        │ • PersonalizedRanking    │
│ • SchemaInference    │        │ • PredictiveCache        │
│ • HybridOntology  ⭐ │        │ • AttributeDiscovery     │
└──────────────────────┘        └──────────────────────────┘
                                             │
                            ┌────────────────┴────────────┐
                            v                             v
                ┌──────────────────────┐    ┌──────────────────────┐
                │  Legacy Engines      │    │  Deprecated          │
                │  (To be migrated)    │    │  (Will be removed)   │
                ├──────────────────────┤    ├──────────────────────┤
                │ • UniversalOntology  │    │ • GiftGenieEngine ⚠️ │
                │   Generator          │    │                      │
                │   (→ HybridOntology) │    │   Use Universal      │
                └──────────────────────┘    │   instead            │
                                            └──────────────────────┘
```

---

## Engines Détaillés

### 1. UniversalDecisionEngine ⭐ (Master)

**Location**: `app/core/universal_engine.py`  
**Version**: 2.0.0  
**Status**: ✅ Production-Ready

**Purpose**: 
Orchestrateur universel qui fonctionne avec N'IMPORTE QUEL domaine et N'IMPORTE QUELLE source de données.

**Responsibilities**:
- Domain detection automatique
- Schema inference depuis APIs
- Query understanding (NLP)
- Universal retrieval via adapters
- Universal ranking
- Hierarchical explainability

**Usage**:
```python
from app.core import UniversalDecisionEngine, UniversalQuery
from app.core.adapter_bridge import create_universal_adapter
from app.services.adapters.factory import get_adapter

# Initialize
engine = UniversalDecisionEngine()

# Get adapter
base_adapter = get_adapter("amazon")
universal_adapter = create_universal_adapter(base_adapter)

# Create query
query = UniversalQuery(
    text="Find a tech gift under 100 euros",
    max_results=10
)

# Discover
response = await engine.discover(query, universal_adapter)

# Results
for result in response.results:
    print(f"{result.rank}. {result.title} - {result.score}")
```

**API Endpoint**: `POST /api/v2/universal/discover`

**Dependencies**:
- `DomainDetector`
- `SchemaInferenceEngine`
- `HybridOntologyEngine`
- Platform adapters (via `AdapterBridge`)

**Metrics**:
- Total requests
- Average latency
- Success rate

---

### 2. Core Sub-Engines

#### 2.1 DomainDetector

**Location**: `app/core/domain_detector.py`  
**Purpose**: Automatic domain detection from query

**Modes**:
- Rule-based (production)
- ML-based (Phase 2)

**Domains Supported**:
- E-commerce
- Public Procurement
- Lead Generation
- Real Estate
- Job Market
- Generic API

**Usage**:
```python
from app.core import DomainDetector

detector = DomainDetector()
domain_context = await detector.detect(
    query_text="Find a gift",
    data_source_metadata={"platform": "amazon"}
)

print(f"Domain: {domain_context.domain_type}")
print(f"Confidence: {domain_context.confidence}")
```

---

#### 2.2 SchemaInferenceEngine

**Location**: `app/core/schema_inference.py`  
**Purpose**: Automatic API schema inference

**Strategies**:
- REST exploration (production)
- OpenAPI/Swagger (Phase 2)
- GraphQL introspection (Phase 2)

**Usage**:
```python
from app.core.schema_inference import SchemaInferenceEngine

engine = SchemaInferenceEngine()
schema = await engine.infer(adapter)

print(f"Schema type: {schema.schema_type}")
print(f"Entities: {list(schema.entities.keys())}")
```

---

#### 2.3 HybridOntologyEngine ⭐ (Innovation)

**Location**: `app/core/ontology/hybrid_engine.py`  
**Purpose**: Triple-mode ontology (static/dynamic/hybrid)

**Modes**:
1. **Static** (<10ms) - Pre-generated batch
2. **Dynamic** (<200ms) - On-the-fly LLM
3. **Hybrid** (Best) - Confidence-based routing

**Components**:
- `StaticOntologyGenerator`
- `DynamicOntologyGenerator`
- `ConfidenceRouter`

**Usage**:
```python
from app.core.ontology import HybridOntologyEngine, OntologyMode
from app.core.ontology.types import OntologyGenerationContext

engine = HybridOntologyEngine(default_mode=OntologyMode.HYBRID)

context = OntologyGenerationContext(
    query="tech gadgets",
    domain="ecommerce"
)

result = await engine.generate(context)

print(f"Mode used: {result.mode_used}")
print(f"Concepts: {result.concept_count}")
print(f"Confidence: {result.confidence}")
```

---

### 3. Specialized Engines

#### 3.1 PersonalizedRankingEngine

**Location**: `app/engine/personalized_ranking.py`  
**Purpose**: ML-based personalized ranking

**Features**:
- User profiling
- Segment detection
- Learning from feedback
- A/B testing support

**Status**: ✅ Production (standalone)  
**Future**: Integration with UniversalDecisionEngine (Phase 2)

---

#### 3.2 PredictiveCacheEngine

**Location**: `app/engine/predictive_cache.py`  
**Purpose**: Predictive caching based on patterns

**Features**:
- Pattern detection
- Proactive warm-up
- Cache invalidation strategies

**Status**: ✅ Production

---

#### 3.3 AttributeDiscoveryEngine

**Location**: `app/engine/attribute_discovery.py`  
**Purpose**: Automatic attribute extraction from products

**Status**: ✅ Production

---

### 4. Legacy Engines (To be Migrated)

#### 4.1 UniversalOntologyGenerator

**Location**: `app/engine/ontology/universal_generator.py`  
**Purpose**: Batch ontology generation

**Status**: 🟡 Legacy  
**Migration**: → `HybridOntologyEngine` (Phase 3)

**Note**: Toujours utilisé pour batch generation, mais sera remplacé par `HybridOntologyEngine.static_mode`.

---

### 5. Deprecated Engines ⚠️

#### 5.1 GiftGenieEngine

**Location**: `app/engine/router.py`  
**Status**: ⚠️ **DEPRECATED v2.0.0**  
**Will be removed**: v3.0.0

**Replacement**: `UniversalDecisionEngine`

**Migration Guide**:
```python
# ❌ Old (deprecated)
from app.engine.router import GiftGenieEngine

engine = GiftGenieEngine(settings)
result = engine.run(query, platform)

# ✅ New (recommended)
from app.core import UniversalDecisionEngine, UniversalQuery
from app.core.adapter_bridge import create_universal_adapter
from app.services.adapters.factory import get_adapter

engine = UniversalDecisionEngine()
adapter = create_universal_adapter(get_adapter(platform))
query_obj = UniversalQuery(text=query)
response = await engine.discover(query_obj, adapter)
```

**Reason for Deprecation**:
- Incomplete implementation
- Not used in production
- Superseded by UniversalDecisionEngine
- Confusion with new architecture

---

## Usage Guidelines

### When to Use Which Engine?

| Use Case | Engine | Reason |
|----------|--------|--------|
| **Universal search** | `UniversalDecisionEngine` | Multi-domain, comprehensive |
| **E-commerce only (legacy)** | ~~`GiftGenieEngine`~~ | ⚠️ Deprecated, use Universal |
| **Personalized ranking** | `PersonalizedRankingEngine` | Specialized ML ranking |
| **Cache optimization** | `PredictiveCacheEngine` | Specialized caching |
| **Attribute extraction** | `AttributeDiscoveryEngine` | Specialized extraction |
| **Batch ontology** | `UniversalOntologyGenerator` | Legacy batch generation |
| **Hybrid ontology** | `HybridOntologyEngine` | Modern triple-mode |

### Architecture Best Practices

1. **Use UniversalDecisionEngine as main entry point**
   - It orchestrates all specialized engines
   - Provides unified interface
   - Handles all domains

2. **Specialized engines can be used standalone**
   - For specific advanced use cases
   - When you don't need full orchestration
   - Performance-critical paths

3. **Don't bypass UniversalDecisionEngine unless necessary**
   - You lose domain detection
   - You lose schema inference
   - You lose unified explainability

4. **Migrate from deprecated engines**
   - `GiftGenieEngine` → `UniversalDecisionEngine`
   - `UniversalOntologyGenerator` → `HybridOntologyEngine` (Phase 3)

---

## Integration Patterns

### Pattern 1: Full Universal Pipeline

```python
# Complete flow with all features
engine = UniversalDecisionEngine()
adapter = create_universal_adapter(get_adapter(platform))

query = UniversalQuery(
    text="user query",
    include_explanations=True
)

response = await engine.discover(query, adapter)
```

**Use when**: You need complete universal discovery

---

### Pattern 2: With Specialized Ranking

```python
# Universal discovery + specialized ranking
from app.engine.personalized_ranking import PersonalizedRankingEngine

universal_engine = UniversalDecisionEngine()
ranking_engine = PersonalizedRankingEngine(settings)

# Get universal results
response = await universal_engine.discover(query, adapter)

# Apply personalized ranking
ranked = ranking_engine.personalize_rankings(
    response.results,
    ranking_context
)
```

**Use when**: You need personalization on top of universal

---

### Pattern 3: Direct Specialized Engine

```python
# Skip universal, use specialized directly
from app.engine.personalized_ranking import PersonalizedRankingEngine

engine = PersonalizedRankingEngine(settings)

# You provide your own recommendations
my_recommendations = [...]

ranked = engine.personalize_rankings(my_recommendations, context)
```

**Use when**: You have your own pipeline, just need specialized function

---

## Roadmap

### Phase 1 (COMPLETED ✅)
- ✅ UniversalDecisionEngine
- ✅ DomainDetector
- ✅ SchemaInferenceEngine
- ✅ HybridOntologyEngine
- ✅ Deprecate GiftGenieEngine

### Phase 2 (Q1 2025)
- [ ] Integrate PersonalizedRankingEngine into Universal
- [ ] LLM-based dynamic ontology
- [ ] ML domain classifier
- [ ] Learning-to-Rank in Universal

### Phase 3 (Q2 2025)
- [ ] Migrate UniversalOntologyGenerator → HybridOntologyEngine
- [ ] Remove GiftGenieEngine
- [ ] Consolidate all engines under Universal
- [ ] Zero-config adapter discovery

---

## Monitoring & Metrics

### UniversalDecisionEngine Metrics

```python
metrics = engine.get_metrics()

{
    "total_requests": 1523,
    "average_latency_ms": 92.5,
    "total_latency_ms": 140897.5
}
```

### HybridOntologyEngine Metrics

```python
metrics = ontology_engine.get_stats()

{
    "total_requests": 500,
    "static_used": 450,
    "dynamic_used": 30,
    "hybrid_decisions": 20,
    "static_ratio": 0.9,
    "dynamic_ratio": 0.06,
    "hybrid_ratio": 0.04,
    "cache_size": 150
}
```

### DomainDetector Metrics

```python
metrics = detector.get_stats()

{
    "total_detections": 1000,
    "ml_used": 0,
    "rule_based_used": 1000,
    "ml_usage_ratio": 0.0
}
```

---

## References

- **Universal Engine Docs**: `docs/UNIVERSAL_ENGINE.md`
- **API Reference**: `docs/API_V2.md`
- **Migration Guide**: `docs/MIGRATION_V1_TO_V2.md`
- **Phase 1 Report**: `PHASE1_IMPLEMENTATION_REPORT.md`
- **Technical Debt Audit**: `TECHNICAL_DEBT_AUDIT.md`

---

*Last updated: 2025-10-01*  
*Maintained by: AI CTO Team*

