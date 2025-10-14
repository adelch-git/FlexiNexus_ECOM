# 🏗️ Architecture Adapters - Gift Genie

## Vue d'Ensemble

Gift Genie utilise **2 systèmes d'adapters complémentaires** (pas de duplication!):

---

## 📦 Système 1: Production Adapters (`app/adapters/`)

### Interface
```python
from app.adapters.base import BaseAdapter

class EbayAdapter(BaseAdapter):
    async def authenticate(self) -> bool
    async def search_products(self, filters: SearchFilters) -> List[Dict]
    async def extract_taxonomy(self) -> Dict
    def normalize_product(self, raw_product: Dict) -> ProductData
```

### Caractéristiques
- ✅ **Async/await** moderne
- ✅ **BaseAdapter** interface standardisée
- ✅ Production-ready (error handling, retries, metrics)
- ✅ Multi-market support (eBay), Multi-store (Shopify)

### Adapters Disponibles
1. **eBay** (`adapters/ebay/adapter.py`) - 810 lignes
   - eBay Browse API v1
   - Multi-market (US, UK, FR, DE, etc.)
   - OAuth 2.0 application token

2. **Shopify** (`adapters/shopify/adapter.py`) - 857 lignes
   - REST Admin API
   - GraphQL API (bulk operations)
   - Webhook handling (HMAC verification)

3. **Amazon** (`adapters/amazon/adapter.py`)
   - PA-API 5.0
   - SearchItems, GetItems
   - Associate program

### Usage
```python
from app.services.adapters import get_adapter

# Factory pattern - choisit automatiquement le bon adapter
adapter = get_adapter("ebay", settings)
products = await adapter.search_products(filters)
```

---

## 🔧 Système 2: Ontology Building (`app/services/adapters/`)

### Objectif
Outils pour **génération automatique d'ontologies** à partir des APIs.

### Adapters Disponibles

#### 1. EbayAdapter (Legacy)
**Fichier**: `services/adapters/ebay_adapter.py` (14KB)

**Usage**: Ontology generation dans `tools/build_ontologies_auto.py`

```python
from ..services.adapters.ebay_adapter import EbayAdapter as LegacyEbayAdapter

# Utilisé pour extraction taxonomie eBay
adapter = LegacyEbayAdapter(client=EbayClient())
taxonomy = adapter.extract_taxonomy()
# → Génère ontology/ebay/concepts.yml
```

**Pourquoi garder**:
- ✅ Utilisé activement par ontology builder
- ✅ Interface différente (sync, pas BaseAdapter)
- ✅ Optimisé pour taxonomy extraction (pas search)

#### 2. GenericAdapter
**Fichier**: `services/adapters/generic_adapter.py` (22KB)

**Usage**: Adapter configurable via YAML pour APIs custom

```yaml
# config/adapters/custom_api.yml
platform_name: "custom_api"
base_url: "https://api.example.com"
authentication:
  type: "bearer"
  token_env: "CUSTOM_API_TOKEN"
endpoints:
  search: "/products/search"
field_mappings:
  - source: "product_name"
    target: "title"
```

**Fonctionnalités**:
- ✅ Zero-code integration pour APIs custom
- ✅ Field mapping configurable
- ✅ Multiple auth types (Bearer, API Key, OAuth)

---

## 🎯 Quand Utiliser Quel Système?

### Production Runtime (recherche produits, API calls)
👉 **Utiliser**: `app/adapters/` (BaseAdapter)

```python
from app.services.adapters import get_adapter

adapter = get_adapter("ebay")
results = await adapter.search_products(filters)
```

### Ontology Generation (génération concepts.yml)
👉 **Utiliser**: `app/services/adapters/` (Legacy/Generic)

```python
from app.services.adapters.ebay_adapter import EbayAdapter

adapter = EbayAdapter(client=EbayClient())
taxonomy = adapter.extract_taxonomy()
generate_ontology(taxonomy)
```

### Custom API Integration (pas eBay/Shopify/Amazon)
👉 **Utiliser**: `GenericAdapter` avec YAML config

```python
from app.services.adapters.generic_adapter import (
    GenericAPIAdapter,
    load_adapter_config
)

config = load_adapter_config("config/adapters/myapi.yml")
adapter = GenericAPIAdapter(config)
```

---

## 🔄 Migration Future

À terme, les 2 systèmes peuvent être unifiés en étendant BaseAdapter:

```python
class BaseAdapter(ABC):
    # Méthodes existantes
    async def search_products(...)
    async def extract_taxonomy(...)
    
    # Nouvelles méthodes pour ontology building
    async def extract_full_taxonomy(self) -> DetailedTaxonomy
    async def generate_concepts(self) -> List[Concept]
    def export_ontology_yaml(self) -> str
```

Mais pour l'instant, les 2 systèmes coexistent harmonieusement!

---

## ✅ Conclusion

- ✅ **Pas de duplication**: 2 systèmes avec objectifs différents
- ✅ **Production + Tooling**: Séparation claire des responsabilités
- ✅ **Évolutif**: Peut être unifié plus tard si nécessaire
- ✅ **Documenté**: Architecture claire pour éviter confusion

**Les 2 systèmes sont nécessaires et complémentaires!**

