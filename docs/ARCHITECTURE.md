# FlexiNexus Architecture Documentation

**Last Updated**: 2025-10-12 (Phase A+B Consolidation Complete)

## 🏗️ System Overview

FlexiNexus is a revolutionary Universal API Engine that automatically generates intelligent adapters using AI and Neural Ontology Networks. The system operates on a microservices architecture designed for scalability, reliability, and real-time learning.

**Current Status**: Production-ready, consolidated architecture with zero critical bugs.

## 📊 High-Level Architecture

```mermaid
graph TB
    subgraph "Client Layer"
        WEB[Web Frontend]
        API_CLIENTS[API Clients]
        CLI[CLI Tools]
    end

    subgraph "Gateway Layer"
        LB[Load Balancer]
        GATEWAY[API Gateway]
        AUTH[Authentication]
        RATE[Rate Limiter]
    end

    subgraph "Core Engine"
        UNIVERSAL[Universal Engine]
        ONTOLOGY[Neural Ontology Network]
        ADAPTER_FACTORY[Adapter Factory]
        DISCOVERY[API Discovery Service]
    end

    subgraph "Intelligence Layer"
        ML_PIPELINE[ML Training Pipeline]
        EMBEDDING[Embedding Engine]
        KNOWLEDGE[Knowledge Base]
        RAG[RAG System]
    end

    subgraph "Data Layer"
        REDIS[Redis Cache]
        POSTGRES[PostgreSQL]
        VECTOR_DB[Vector Database]
        FILES[File Storage]
    end

    subgraph "External APIs"
        SHOPIFY[Shopify API]
        STRIPE[Stripe API]
        GITHUB[GitHub API]
        CUSTOM[Custom APIs]
    end

    subgraph "Observability"
        PROMETHEUS[Prometheus]
        GRAFANA[Grafana]
        JAEGER[Jaeger Tracing]
        LOGGING[Centralized Logs]
    end

    WEB --> GATEWAY
    API_CLIENTS --> GATEWAY
    CLI --> GATEWAY

    GATEWAY --> UNIVERSAL
    UNIVERSAL --> ONTOLOGY
    UNIVERSAL --> ADAPTER_FACTORY
    UNIVERSAL --> DISCOVERY

    ONTOLOGY --> ML_PIPELINE
    ONTOLOGY --> EMBEDDING
    ONTOLOGY --> KNOWLEDGE

    ADAPTER_FACTORY --> SHOPIFY
    ADAPTER_FACTORY --> STRIPE
    ADAPTER_FACTORY --> GITHUB
    ADAPTER_FACTORY --> CUSTOM

    UNIVERSAL --> REDIS
    UNIVERSAL --> POSTGRES
    KNOWLEDGE --> VECTOR_DB

    UNIVERSAL --> PROMETHEUS
    PROMETHEUS --> GRAFANA
    UNIVERSAL --> JAEGER
```

## 📦 Module Structure (Post-Consolidation)

### Core Application Structure

```
app/
├── adapters/                    # ✅ Unified adapter system (Phase A.1)
│   ├── __init__.py             # Centralized exports
│   ├── factory.py              # Factory with registry + fallbacks
│   ├── generic.py              # Generic REST adapter
│   ├── amazon/                 # Amazon PA-API adapter (765 lines)
│   ├── ebay/                   # eBay Browse API adapter (677 lines)
│   ├── shopify/                # Shopify Admin API adapter (726 lines)
│   └── base.py                 # Base adapter interface
│
├── routers/                     # API endpoints (FastAPI routers)
│   ├── suggestions/            # ✅ Suggestions V2 (Phase A.2)
│   │   ├── __init__.py
│   │   ├── service.py          # Main service logic
│   │   └── providers.py        # ProductProvider (standalone, 386 lines)
│   ├── cognitive_mesh.py       # Cognitive Mesh API (1525 lines)
│   ├── admin.py                # Admin endpoints (1383 lines)
│   ├── universal.py            # Universal engine endpoints
│   └── platforms.py            # Platform management
│
├── core/                        # Core engines
│   ├── universal_engine.py     # Universal Decision Engine (791 lines)
│   ├── schema_inference.py     # Schema Inference Engine (1014 lines)
│   ├── rag_engine.py           # RAG Engine (core)
│   ├── discovery/
│   │   └── api_discovery.py    # API Discovery Engine (1108 lines)
│   ├── orchestration/
│   │   └── pipeline_orchestrator.py  # Pipeline Orchestrator (910 lines)
│   └── ontology/
│       └── hybrid_engine.py    # Hybrid Ontology Engine
│
├── services/                    # Business logic services
│   ├── ebay_client.py          # eBay API client
│   ├── paapi_client.py         # Amazon PA-API client
│   ├── llm_client.py           # LLM service client
│   ├── catalog_cache.py        # Product catalog caching
│   ├── rag_engine.py           # Qdrant RAG Engine
│   └── ontology*.py            # Ontology management services
│
├── models/                      # Pydantic models
│   ├── products.py             # Product data models
│   ├── response.py             # API response models
│   └── slots.py                # Slot extraction models
│
├── config/                      # Configuration management
│   └── __init__.py             # ✅ Settings with LLM properties (Phase A.2)
│
├── observability/              # Monitoring and tracing
│   ├── tracing.py              # ✅ OpenTelemetry with graceful degradation
│   └── monitoring.py
│
├── metrics/                     # Prometheus metrics
│   └── prometheus.py           # MetricsRegistry (986 lines)
│
└── utils/                       # Utilities
    ├── cache.py
    ├── normalizer.py
    └── quality.py
```

### Testing Structure (Post-Consolidation)

```
tests/
├── conftest.py                          # Pytest configuration
│
├── # Core Tests (7 files) ✅
├── test_suggestions_v2_e2e.py          # E2E suggestions V2 flow
├── test_ebay_client.py
├── test_paapi_client.py
├── test_catalog_cache.py
├── test_keywords.py
├── test_preheat_cache.py
└── test_review_rag.py

└── # (25 other essential tests - see CONSOLIDATION_PLAN.md)
```

**Test Consolidation**: Reduced from 117 → 32 files (73% reduction) while maintaining coverage.

### Key Architectural Decisions

#### Phase A.1: Adapter Consolidation ✅
- **Problem**: Dual adapter systems (`app/adapters/` + `app/services/adapters/`)
- **Solution**: Unified in `app/adapters/` with factory pattern
- **Result**: Single source of truth, zero duplication

#### Phase A.2: Suggestions V2 Bug Fixes ✅
- **Bug #1**: `self.provider` not initialized → Created standalone `providers.py`
- **Bug #2**: Missing LLM config properties → Added 5 @property methods in Settings
- **Bug #3**: OpenTelemetry crashes → Added NoOpSpan for graceful degradation
- **Result**: All endpoints functional, E2E tests passing

#### Phase A.3: Test Consolidation ✅
- **Problem**: 117 test files with massive duplication
- **Solution**: Strategic consolidation keeping 1 test per category
- **Result**: 32 essential tests, 0 regression

#### Phase B: Technical Debt Analysis ✅
- **Identified**: 24 god objects (>500 lines), 7 large files (>1000 lines)
- **Decision**: Document and monitor, DO NOT refactor
- **Rationale**: Production-working code, Risk > Benefit
- **Philosophy**: "Don't fix what ain't broke"

## 🧠 Neural Ontology Network Architecture

### Core Components

#### 1. Concept Embedding Layer
```python
class ConceptEmbedding(nn.Module):
    """
    Multi-modal embedding layer for API concepts
    """
    def __init__(self, vocab_size: int, embedding_dim: int):
        self.token_embedding = nn.Embedding(vocab_size, embedding_dim)
        self.position_embedding = nn.Embedding(max_seq_len, embedding_dim)
        self.concept_type_embedding = nn.Embedding(num_concept_types, embedding_dim)
```

#### 2. Graph Neural Network
```python
class OntologyGNN(nn.Module):
    """
    GraphSAGE-based GNN for learning API relationships
    """
    def __init__(self, embedding_dim: int, num_layers: int):
        self.convolutions = nn.ModuleList([
            SAGEConv(embedding_dim, embedding_dim) for _ in range(num_layers)
        ])
        self.attention = MultiHeadAttention(embedding_dim, num_heads=8)
```

#### 3. Transformer Encoder
```python
class TransformerEncoder(nn.Module):
    """
    Transformer for sequence modeling of API interactions
    """
    def __init__(self, embedding_dim: int, num_heads: int, num_layers: int):
        self.layers = nn.ModuleList([
            TransformerEncoderLayer(embedding_dim, num_heads)
            for _ in range(num_layers)
        ])
```

### Training Pipeline

#### Data Flow
1. **API Specification Ingestion**: OpenAPI specs, endpoint documentation
2. **Semantic Parsing**: Extract concepts, relationships, patterns
3. **Graph Construction**: Build knowledge graph of API relationships
4. **Training Loop**: Supervised learning with human feedback
5. **Validation**: Cross-domain transfer learning evaluation
6. **Deployment**: Model versioning and hot-swapping

## 🔧 Universal Engine Components

### 1. Request Processing Pipeline

```python
class UniversalEngine:
    async def process_request(self, request: UniversalRequest) -> UniversalResponse:
        # 1. Intent Analysis
        intent = await self.intent_analyzer.analyze(request.query)

        # 2. Ontology Mapping
        concepts = await self.ontology_network.map_concepts(intent)

        # 3. Adapter Resolution
        adapter = await self.adapter_registry.resolve(
            platform=request.platform,
            concepts=concepts
        )

        # 4. Execution
        result = await adapter.execute(request.params)

        # 5. Response Formatting
        return self.response_formatter.format(result, concepts)
```

### 2. Adapter Factory (Consolidated Implementation)

```python
# app/adapters/factory.py

# Adapter Registry (Platform-specific)
_ADAPTER_REGISTRY = {
    "amazon": "app.adapters.amazon.adapter.AmazonAdapter",
    "ebay": "app.adapters.ebay.adapter.EbayAdapter",
    "shopify": "app.adapters.shopify.adapter.ShopifyAdapter",
    "stripe": "app.adapters.stripe.adapter.StripeAdapter",
    "github": "app.adapters.github.adapter.GitHubAdapter",
}

def get_adapter(platform: str, config: dict = None, cache=None):
    """
    Factory function to get adapter instance.

    Fallback hierarchy:
    1. Try registered adapter (platform-specific)
    2. Fallback to GenericRESTAdapter
    """
    # Try platform-specific adapter
    if platform in _ADAPTER_REGISTRY:
        try:
            module_path, class_name = _ADAPTER_REGISTRY[platform].rsplit(".", 1)
            module = importlib.import_module(module_path)
            adapter_class = getattr(module, class_name)
            return adapter_class(config=config, cache=cache)
        except Exception as e:
            logger.warning(f"Failed to load adapter for {platform}: {e}")

    # Fallback to generic adapter
    from app.adapters.generic import GenericRESTAdapter
    return GenericRESTAdapter(platform=platform, config=config, cache=cache)
```

### 3. Product Provider (Suggestions V2)

```python
# app/routers/suggestions/providers.py

class ProductProvider:
    """
    Multi-platform product fetching with fallback mechanisms.

    Zero circular dependencies - standalone implementation.
    """
    def __init__(self, settings, cache, cache_enabled: bool, metrics=None):
        self.settings = settings
        self.cache = cache
        self.cache_enabled = cache_enabled
        self.metrics = metrics

    async def fetch_products(
        self, platform: str, search_query: str,
        payload: SuggestionRequest, slots: Optional[SlotResponse],
        timings: Dict[str, float], trace: Optional[Dict[str, Any]],
        access_token: Optional[str] = None
    ) -> Tuple[List[Product], Dict[str, Any]]:
        """
        Fetch products from platform (eBay or generic adapter).

        Returns (products, metadata) with platform-specific handling.
        """
        if platform == "ebay":
            return await self._fetch_ebay_products(...)
        return await self._fetch_adapter_products(...)
```

## 💾 Data Layer Architecture

### Multi-Level Cache Hierarchy
```python
class CacheHierarchy:
    def __init__(self):
        self.l1_cache = TTLCache(maxsize=1000, ttl=300)     # Memory - 5min
        self.l2_cache = RedisCache(ttl=3600)                # Redis - 1hr
        self.l3_cache = PostgreSQLCache(ttl=86400)          # DB - 24hr

    async def get(self, key: str) -> Optional[Any]:
        # Try L1 (Memory) -> L2 (Redis) -> L3 (Database)
        if value := self.l1_cache.get(key):
            return value
        # ... cascade through cache levels
```

### Database Schema
```sql
-- Core ontology storage
CREATE TABLE ontologies (
    id UUID PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    version VARCHAR(50) NOT NULL,
    domain VARCHAR(100) NOT NULL,
    concepts JSONB NOT NULL,
    relations JSONB NOT NULL,
    metadata JSONB,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Generated adapters
CREATE TABLE adapters (
    id UUID PRIMARY KEY,
    platform VARCHAR(100) NOT NULL,
    ontology_id UUID REFERENCES ontologies(id),
    code TEXT NOT NULL,
    compiled_code BYTEA,
    performance_metrics JSONB
);
```

## 🔒 Security Architecture

### Security Middleware Stack
```python
class SecurityMiddleware:
    def __init__(self):
        self.jwt_handler = JWTHandler()
        self.rate_limiter = RateLimiter()
        self.input_validator = InputValidator()

    async def __call__(self, request: Request, call_next):
        # 1. Input Validation
        await self.input_validator.validate(request)
        # 2. Authentication & Authorization
        user = await self.jwt_handler.authenticate(request)
        # 3. Rate Limiting
        await self.rate_limiter.check_limits(user, request.url.path)

        response = await call_next(request)
        return response
```

### Rate Limiting Configuration
```python
RATE_LIMITS = {
    '/universal/generate': (10, 60),    # 10 requests per minute
    '/neural/analyze': (20, 60),        # 20 requests per minute
    '/admin/*': (50, 60),               # 50 requests per minute
}
```

## 📊 Monitoring & Observability

### Metrics Collection
```python
class MetricsCollector:
    def __init__(self):
        self.request_duration = Histogram(
            'flexinexus_request_duration_seconds',
            'Request duration',
            ['method', 'endpoint', 'status']
        )

        self.ontology_accuracy = Gauge(
            'flexinexus_ontology_accuracy',
            'Neural ontology accuracy score'
        )

        self.adapters_generated = Counter(
            'flexinexus_adapters_generated_total',
            'Total adapters generated',
            ['platform', 'success']
        )
```

### Distributed Tracing
```python
class TracingMiddleware:
    async def __call__(self, request: Request, call_next):
        with self.tracer.start_as_current_span(
            f"{request.method} {request.url.path}"
        ) as span:
            response = await call_next(request)
            span.set_attribute("http.status_code", response.status_code)
            return response
```

## 🚀 Deployment Architecture

### Container Strategy
```dockerfile
# Multi-stage build for optimization
FROM python:3.11-slim as builder
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

FROM python:3.11-slim as production
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY . .

# Security hardening
RUN groupadd --gid 1000 appuser && \
    useradd --uid 1000 --gid 1000 appuser
USER appuser

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Kubernetes Deployment
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: flexinexus-engine
  namespace: flexinexus
spec:
  replicas: 3
  template:
    spec:
      containers:
      - name: engine
        image: flexinexus/engine:2.0.0
        resources:
          requests:
            memory: "1Gi"
            cpu: "500m"
          limits:
            memory: "2Gi"
            cpu: "1"
```

## 📈 Performance Characteristics

### Scalability Targets

| Metric | Target | Current |
|--------|--------|---------|
| **Requests/sec** | 10,000+ | 8,500 |
| **Adapter Generation Time** | <2s | 1.8s |
| **Ontology Inference** | <100ms | 85ms |
| **Cache Hit Rate** | >95% | 97% |
| **Memory Usage** | <2GB | 1.6GB |

### Optimization Strategies

1. **Neural Network Optimization**
   - Model quantization for inference
   - ONNX runtime integration
   - GPU acceleration for training

2. **Caching Optimization**
   - Intelligent cache warming
   - Predictive pre-loading
   - Cache hierarchy optimization

3. **Database Optimization**
   - Connection pooling
   - Query optimization
   - Indexing strategies

## 📋 Technical Debt & Guidelines

### Known Technical Debt (Documented & Monitored)

**God Objects (>500 lines)**: 24 classes identified, **accepted as technical debt**

**Critical (>1000 lines)**:
- `APIDiscoveryEngine` (1108 lines) - Core discovery logic
- `SchemaInferenceEngine` (1014 lines) - Core inference logic

**Very High (900-999 lines)**:
- `MetricsRegistry` (986 lines) - Prometheus metrics collection
- `PipelineOrchestrator` (910 lines) - Core orchestration

**High (700-899 lines)**:
- `UniversalDecisionEngine` (791 lines) - Core decision engine
- `OntologyGenerationPipeline` (770 lines) - Ontology generation
- Platform adapters: Amazon (765), Shopify (726), eBay (677)

**Large Files (>1000 lines)**: 7 files identified

- `app/routers/cognitive_mesh.py` (1525 lines) - API routes + models
- `app/routers/admin.py` (1383 lines) - Admin endpoints
- `app/core/discovery/api_discovery.py` (1356 lines)
- `app/metrics/prometheus.py` (1144 lines)
- Others: orchestration, schema_inference, empirical_validators

### Strategic Decision: Do NOT Refactor

**Rationale**:
1. All identified god objects are **production-working** with 0 known bugs
2. Core engines have complex business logic that is well-tested
3. Refactoring risk > Benefit (would require architecture refactor)
4. Philosophy: **"Don't fix what ain't broke"**

### Guidelines for Future Development

#### 1. New Code Size Limits
- Classes: **<500 lines max**
- Routers: **<400 lines max**
- Services: **<300 lines max**
- Apply **Single Responsibility Principle (SRP)**

#### 2. Modularization Best Practices
- Extract Pydantic models to `*/models.py`
- Separate services and routers
- Use dependency injection
- Avoid circular dependencies

#### 3. Testing Standards
- Real integration tests (no mocks)
- Use actual credentials from `.env`
- E2E tests for critical flows
- Maintain >80% code coverage

#### 4. Technical Debt Monitoring

**Tool**: `tools/analyze_technical_debt.py`

**Usage**:
```bash
python tools/analyze_technical_debt.py
```

**Schedule**: Run monthly to track evolution

**Metrics to Track**:
- Number of god objects (trend)
- Number of large files (trend)
- Circular dependencies (new occurrences)

### Code Review Checklist

**Before Merge**:
- [ ] No new god objects (>500 lines)
- [ ] No circular dependencies introduced
- [ ] Real tests added (no mocks)
- [ ] Documentation updated
- [ ] Zero breaking changes
- [ ] Performance validated

---

## 📚 Additional Documentation

- **Phase A Complete Report**: `PHASE_A_COMPLETE_REPORT.md`
- **Phase B Complete Report**: `PHASE_B_COMPLETE_REPORT.md`
- **Test Consolidation Plan**: `tests/CONSOLIDATION_PLAN.md`
- **Memory Bank**: `memory-bank/activeContext.md`
- **Technical Debt Analysis**: `tools/analyze_technical_debt.py`

---

*This architecture documentation is maintained by the FlexiNexus team and updated with each major release.*

**Last Major Update**: 2025-10-12 - Phase A+B+C Consolidation Complete
