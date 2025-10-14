# 🔄 Guide de Migration: Legacy → FlexiNexus

**Date**: 2025-10-12
**Version FlexiNexus**: 1.0.0
**Public**: Développeurs, Tech Leads, Nouveaux Contributeurs

---

## 📋 Table des Matières

1. [Vue d'Ensemble](#vue-densemble)
2. [Architecture Comparison](#architecture-comparison)
3. [Mapping Composants](#mapping-composants)
4. [Patterns de Code](#patterns-de-code)
5. [Imports & Dépendances](#imports--dépendances)
6. [Tests](#tests)
7. [Checklist Migration](#checklist-migration)

---

## 🏗️ Vue d'Ensemble

### Transformation Architecturale

**Legacy** (Monolithique):
```
curateur-cadeaux/backend/app/
└── Tout mélangé (66 fichiers)
```

**FlexiNexus** (Core → Packs → Wrappers):
```
flexinexus/
├── core/         # Universal
├── packs/        # Domaines
└── wrappers/     # Applications
```

### Philosophie

| Aspect | Legacy | FlexiNexus |
|--------|--------|------------|
| **Scope** | Gift Genie uniquement | Multi-domaines |
| **Architecture** | Monolithique | Modulaire (Core-Packs-Wrappers) |
| **Extensibilité** | Limitée | Illimitée |
| **Réutilisabilité** | Faible | Maximale |

---

## 🔀 Architecture Comparison

### Legacy Structure
```
curateur-cadeaux/backend/app/
├── routers/                # Endpoints
│   ├── suggestions/        # 10 fichiers fragmentés
│   ├── clarify.py
│   └── shopify_*.py
├── services/               # Business logic
├── models/                 # Data models
├── core/                   # Core (mélangé avec business)
└── admin/                  # Admin tools
```

### FlexiNexus Structure
```
flexinexus/
├── core/                          # UNIVERSAL
│   ├── intelligence/              # Field matching (generic)
│   ├── discovery/                 # API discovery
│   ├── ontology/                  # Ontology generation
│   ├── generation/                # Adapter generation
│   ├── validation/                # Validators
│   └── security/                  # Security middleware
│
├── packs/                         # DOMAIN-SPECIFIC
│   └── ecommerce/
│       ├── ecommerce_pack.py      # Pack definition
│       ├── adapters/              # eBay, Shopify, Amazon
│       ├── transforms/            # E-commerce transformers
│       └── validators/            # E-commerce validators
│
└── wrappers/                      # APPLICATIONS
    └── gift_genie/
        ├── app.py                 # FastAPI app
        ├── routers/               # Gift Genie routes
        └── engine/                # Gift Genie engine
```

---

## 🗺️ Mapping Composants

### Routers

| Legacy | FlexiNexus | Type | Notes |
|--------|------------|------|-------|
| `routers/suggestions/` (10 fichiers) | `routers/suggestions.py` | ✅ Consolidé | 783 lignes comprehensive |
| `routers/clarify.py` | `wrappers/gift_genie/routers/clarify.py` | ✅ Migré | App-specific |
| `routers/compare.py` | `wrappers/gift_genie/routers/compare.py` | ✅ Migré | App-specific |
| `routers/engagement.py` | `wrappers/gift_genie/routers/engagement.py` | ✅ Migré | App-specific |
| `routers/shopify_proxy.py` | `wrappers/gift_genie/routers/shopify_proxy.py` | ✅ Migré | App-specific |
| `routers/admin.py` | `core/admin/` | ✅ Migré | Universal admin |

### Core Components

| Legacy | FlexiNexus | Transformation |
|--------|------------|----------------|
| `core/adapter_bridge.py` | `core/adapter_bridge.py` | ✅ Amélioré |
| `core/consensus.py` | `core/consensus/` | ✅ Réorganisé |
| `core/intelligence/integration.py` | `core/intelligence/integration.py` | ✅ Migré |
| `core/intelligence/heuristic/` | `core/intelligence/heuristic/` | ✅ Migré |
| `core/ontology/` | `core/ontology/` | ✅ Enhanced |
| `core/generation/semantic_models.py` | `core/generation/semantic_models.py` | ✅ Migré |
| `core/discovery/api_discovery.py` | `core/discovery/api_discovery.py` | ✅ Réimplémenté |

### Bridge Components (Réimplémentés)

| Legacy | FlexiNexus Équivalent | Type |
|--------|----------------------|------|
| `bridge/discovery_ontology_bridge.py` | `core/ontology/schema_to_onto.py` + `core/discovery/schema_analyzer.py` | ✅ Réimplémenté (modulaire) |
| `bridge/e2e_ontology_pipeline.py` | Orchestration dans `core/` | ✅ Réorganisé |
| `bridge/empirical_validator.py` | `core/validation/empirical_validators.py` | ✅ Migré |
| `bridge/llm_concept_enhancer.py` | `.archives/` (référence) | 📦 Archivé |

### Services

| Legacy | FlexiNexus | Notes |
|--------|------------|-------|
| `services/ontology.py` | `core/ontology/` | Réorganisé en modules |
| `services/llm_client.py` | `core/services/llm_enhanced.py` | Enhanced version |
| `services/catalog_cache.py` | `packs/ecommerce/cache/` | Pack-specific |
| `services/ebay_client.py` | `packs/ecommerce/adapters/ebay/` | Pack adapter |
| `services/paapi_client.py` | `packs/ecommerce/adapters/amazon/` | Pack adapter |

### Models

| Legacy | FlexiNexus | Notes |
|--------|------------|-------|
| `models/products.py` | `core/models/products.py` | Universal model |
| `models/slots.py` | `core/models/slots.py` | Universal model |
| `models/response.py` | `core/models/response.py` | Universal model |

---

## 💻 Patterns de Code

### Pattern 1: Imports

#### ❌ Avant (Legacy)
```python
# Triple-dot imports relatifs
from ...services import ontology
from ...models.products import Product

# Imports app.*
from app.services.ontology import OntologyRuntime
```

#### ✅ Après (FlexiNexus)
```python
# Imports absolus et explicites
from flexinexus.core.ontology import hybrid_engine
from flexinexus.core.models.products import Product

# Pack imports
from flexinexus.packs.ecommerce import ECommercePack
```

---

### Pattern 2: Service Initialization

#### ❌ Avant (Legacy)
```python
# app/services/ontology.py
class OntologyRuntime:
    def __init__(self, base_dir: str):
        # Monolithic service
        pass
```

#### ✅ Après (FlexiNexus)
```python
# flexinexus/core/ontology/hybrid_engine.py
class HybridOntologyEngine:
    def __init__(self, pack: BasePack):
        # Pack-based initialization
        self.pack = pack
        self.domain = pack.domain
```

---

### Pattern 3: Routers

#### ❌ Avant (Legacy - Fragmenté)
```python
# routers/suggestions/router.py
from .service import SuggestionsService
from .models import SuggestionRequest

@router.post("/")
async def get_suggestions(...):
    # Import externe
    service = SuggestionsService()
```

#### ✅ Après (FlexiNexus - Consolidé)
```python
# flexinexus/routers/suggestions.py
# Tout dans 1 fichier, bien organisé

# Section 1: Models
class SuggestionRequest(BaseModel): ...

# Section 2: Service
class SuggestionsService: ...

# Section 3: Routes
@router.post("/")
async def get_suggestions(...):
    # Service interne
    service = SuggestionsService()
```

---

### Pattern 4: Adapters

#### ❌ Avant (Legacy)
```python
# services/ebay_client.py
# Hard-coded e-commerce logic in service
```

#### ✅ Après (FlexiNexus)
```python
# packs/ecommerce/adapters/ebay/adapter.py
class EBayAdapter(BaseAdapter):
    """E-commerce pack adapter."""

    domain = DomainType.ECOMMERCE

    async def search(...):
        # Pack-specific implementation
        pass
```

---

### Pattern 5: Configuration

#### ❌ Avant (Legacy)
```python
# config.py (root)
# Mélange config app et core
```

#### ✅ Après (FlexiNexus)
```python
# flexinexus/core/config.py
# Core config (universal)

# wrappers/gift_genie/config.py
# App-specific config
```

---

## 📦 Imports & Dépendances

### Import Rules

1. **Core → Core**: ✅ OK
   ```python
   from flexinexus.core.intelligence import RobustFieldMatcher
   ```

2. **Pack → Core**: ✅ OK
   ```python
   from flexinexus.core.types import DomainType
   from flexinexus.packs.ecommerce import ECommerceAdapter
   ```

3. **Wrapper → Core + Packs**: ✅ OK
   ```python
   from flexinexus.core.discovery import SimpleAPIDiscovery
   from flexinexus.packs.ecommerce import ECommercePack
   ```

4. **Core → Pack**: ❌ FORBIDDEN
   ```python
   # NEVER do this in core:
   from flexinexus.packs.ecommerce import ...  # ❌
   ```

### Dependency Graph

```
Wrappers
   ↓
  Packs
   ↓
  Core
```

**Rule**: Only downward dependencies. Core NEVER depends on Packs or Wrappers.

---

## 🧪 Tests

### Test Migration

| Legacy Test | FlexiNexus Test | Notes |
|-------------|-----------------|-------|
| `tests/test_suggestions_e2e.py` | `tests/test_suggestions_v2_e2e.py` | Updated E2E |
| `tests/test_catalog_cache.py` | `tests/test_ecommerce_cache.py` | Pack-specific |
| `tests/test_ontology_*.py` | `tests/test_core_ontology.py` | Core tests |

### Test Patterns

#### ❌ Avant (Legacy)
```python
# tests/test_suggestions_e2e.py
from app.routers.suggestions import router
```

#### ✅ Après (FlexiNexus)
```python
# tests/test_suggestions_v2_e2e.py
from flexinexus.routers.suggestions import router
from flexinexus.packs.ecommerce import ECommercePack
```

---

## ✅ Checklist Migration

### Pour Migrer du Code Legacy:

- [ ] **Identifier Layer**
  - [ ] Universal → `flexinexus/core/`
  - [ ] Domain-specific → `flexinexus/packs/{domain}/`
  - [ ] App-specific → `wrappers/{app}/`

- [ ] **Refactorer Imports**
  - [ ] Remplacer `from app.*` → `from flexinexus.*`
  - [ ] Normaliser triple-dot imports → absolus

- [ ] **Adapter Tests**
  - [ ] Update import paths
  - [ ] Use pack system if domain-specific

- [ ] **Vérifier Dépendances**
  - [ ] Core ne dépend PAS de packs
  - [ ] Respect unidirectionnel

- [ ] **Documentation**
  - [ ] Docstrings updated
  - [ ] README si nouveau module

---

## 🔍 Cas d'Usage Courants

### Cas 1: Migrer un Router

**Legacy**: `app/routers/my_router.py`

**Étapes**:
1. Est-ce app-specific ou universal?
   - App-specific → `wrappers/gift_genie/routers/my_router.py`
   - Universal → `flexinexus/routers/my_router.py`

2. Update imports:
   ```python
   # Avant
   from app.services import my_service

   # Après
   from flexinexus.core.services import my_service
   ```

3. Tests:
   ```python
   # tests/test_my_router.py
   from flexinexus.routers.my_router import router
   ```

---

### Cas 2: Migrer un Service

**Legacy**: `app/services/my_service.py`

**Étapes**:
1. Identifier domaine:
   - Universal → `flexinexus/core/services/`
   - E-commerce → `flexinexus/packs/ecommerce/services/`

2. Adapter si utilise pack:
   ```python
   class MyService:
       def __init__(self, pack: Optional[BasePack] = None):
           self.pack = pack or get_default_pack()
   ```

---

### Cas 3: Créer Nouveau Pack

**Besoin**: Support Finance (Stripe, PayPal)

**Étapes**:
1. Créer pack:
   ```bash
   mkdir -p flexinexus/packs/finance
   ```

2. Définir pack:
   ```python
   # flexinexus/packs/finance/finance_pack.py
   class FinancePack(BasePack):
       domain = DomainType.FINANCE
       # ...
   ```

3. Ajouter adapters:
   ```python
   # flexinexus/packs/finance/adapters/stripe_adapter.py
   ```

4. Register:
   ```python
   # flexinexus/main.py
   registry.register(FinancePack())
   ```

---

## 📚 Ressources

### Documentation
- [ADR-001: Core-Packs-Wrappers Architecture](./adr/001-core-packs-wrappers-architecture.md)
- [ADR-002: Bridge Reimplementation](./adr/002-bridge-reimplementation-rationale.md)
- [ADR-003: Suggestions Consolidation](./adr/003-suggestions-consolidation.md)
- [ADR-004: Pack-Based Extensibility](./adr/004-pack-based-extensibility.md)

### Code Reference
- Legacy Archive: `.archives/curateur-cadeaux-20251012/`
- Migration Verification: `MIGRATION_VERIFICATION_FINAL.md`

### Support
- Questions: #flexinexus-help (Slack)
- Issues: GitHub Issues
- Wiki: Internal Wiki

---

## 🎓 Formation

### Pour Nouveaux Développeurs

1. **Lire ADRs** (1h)
   - Comprendre décisions architecturales

2. **Explorer Code** (2h)
   - Core: `flexinexus/core/`
   - Pack exemple: `flexinexus/packs/ecommerce/`
   - Wrapper exemple: `wrappers/gift_genie/`

3. **Exercice Pratique** (2h)
   - Créer mini-pack (ex: Weather pack)
   - Implémenter adapter simple

4. **Review Code Legacy** (1h)
   - Comparer `.archives/` vs nouveau
   - Comprendre évolution

**Total**: 6h onboarding

---

## 🏆 Best Practices

### DO ✅

- Toujours imports absolus (`from flexinexus.core...`)
- Respecter dependency graph (Core ← Packs ← Wrappers)
- Tests par layer (core, pack, wrapper)
- Documentation inline (docstrings)

### DON'T ❌

- Triple-dot imports (`from ...core`)
- Core dépend de packs
- Logique domaine dans core
- Duplication code entre packs

---

**Maintenu par**: FlexiNexus Architecture Team
**Dernière mise à jour**: 2025-10-12
**Version**: 1.0.0
