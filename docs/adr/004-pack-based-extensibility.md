# ADR-004: Pack-Based Extensibility

**Status**: ✅ ACCEPTED

**Date**: 2025-10-12

**Décideurs**: FlexiNexus Product & Engineering Leadership

---

## Context

FlexiNexus vise à être une **plateforme universelle** d'adaptation API, supportant:
- E-commerce (eBay, Shopify, Amazon, Etsy, etc.)
- Finance (Stripe, PayPal, Square, etc.)
- Public Procurement (BOAMP, TED, etc.)
- Social Media (Twitter, LinkedIn, Instagram, etc.)
- ... et tout autre domaine

**Challenge**: Comment structurer le code pour supporter N domaines sans:
- Polluer le core avec logique domaine-spécifique
- Créer duplication entre domaines
- Perdre en maintenabilité avec la croissance

**Question**: Architecture pour extensibilité illimitée?

---

## Decision

Adoption du **Pack System**: Extensions domaine-spécifiques isolées du core.

### Architecture:

```
flexinexus/
├── core/                           # UNIVERSAL: 0 domaine-specific code
│   ├── intelligence/               # Field matching (generic)
│   ├── discovery/                  # API discovery (generic)
│   ├── ontology/                   # Ontology generation (generic)
│   └── generation/                 # Adapter generation (generic)
│
├── packs/                          # DOMAIN EXTENSIONS
│   ├── ecommerce/                  # E-commerce Pack
│   │   ├── __init__.py             # Pack definition
│   │   ├── ecommerce_pack.py       # ECommercePack class
│   │   ├── adapters/               # eBay, Shopify, Amazon
│   │   ├── transforms/             # E-commerce transformers
│   │   ├── validators/             # E-commerce validators
│   │   └── ontologies/             # E-commerce ontologies
│   │
│   ├── finance/                    # Finance Pack
│   │   ├── finance_pack.py         # FinancePack class
│   │   ├── adapters/               # Stripe, PayPal, Square
│   │   └── ...
│   │
│   ├── procurement/                # Public Procurement Pack
│   │   └── ...
│   │
│   └── social/                     # Social Media Pack
│       └── ...
```

---

## Pack Definition Pattern

### Pack Interface:

```python
# flexinexus/core/types/pack.py
class BasePack(ABC):
    """Interface pour tous les packs."""

    @property
    @abstractmethod
    def domain(self) -> DomainType:
        """Domaine du pack (ECOMMERCE, FINANCE, etc.)"""
        pass

    @abstractmethod
    def get_adapters(self) -> Dict[str, Type[BaseAdapter]]:
        """Retourne adapters disponibles."""
        pass

    @abstractmethod
    def get_field_patterns(self) -> Dict[FieldSemantic, List[str]]:
        """Retourne patterns de détection domaine-spécifiques."""
        pass
```

### Pack Implementation Example:

```python
# flexinexus/packs/ecommerce/ecommerce_pack.py
class ECommercePack(BasePack):
    """E-commerce domain pack."""

    @property
    def domain(self) -> DomainType:
        return DomainType.ECOMMERCE

    def get_adapters(self) -> Dict[str, Type[BaseAdapter]]:
        return {
            "ebay": EBayAdapter,
            "shopify": ShopifyAdapter,
            "amazon": AmazonAdapter,
            "stripe": StripeAdapter,  # E-commerce payment
        }

    def get_field_patterns(self) -> Dict[FieldSemantic, List[str]]:
        return {
            ECommerceSemantic.PRICE: [
                r"price", r"cost", r"amount", r"value"
            ],
            ECommerceSemantic.IMAGE: [
                r"image", r"img", r"picture", r"photo"
            ],
            # ... patterns e-commerce
        }

    def get_transformers(self) -> Dict[str, Transformer]:
        """Transformers domaine-spécifiques."""
        return {
            "ebay": EbayTransformer(),
            "shopify": ShopifyTransformer(),
        }
```

---

## Rationale

### Problèmes Sans Packs:

❌ **Core Pollué**
```python
# BAD: Logique domaine dans core
if domain == "ecommerce":
    # E-commerce logic
elif domain == "finance":
    # Finance logic
# → Croissance infinie du core
```

❌ **Duplication Entre Domaines**
- Même code réimplémenté par domaine
- Patterns similaires non réutilisés

❌ **Coupling Fort**
- Changement e-commerce affecte finance
- Tests interdépendants

### Bénéfices Pack System:

✅ **Core Universel & Stable**
```python
# Core reste generic
field_match = core.intelligence.match_field(
    field_name,
    patterns=pack.get_field_patterns()  # Pack fournit patterns
)
```

✅ **Isolation Domaines**
- Pack E-commerce indépendant de Finance
- Tests isolés
- Développement parallèle

✅ **Extensibilité Infinie**
```python
# Ajouter nouveau domaine = créer pack
class HealthcarePack(BasePack):  # Nouveau domaine
    domain = DomainType.HEALTHCARE
    # ...
```

✅ **Lazy Loading**
```python
# Charger packs à la demande
if domain == DomainType.ECOMMERCE:
    pack = import_pack("ecommerce")  # Load on demand
```

---

## Implementation Strategy

### Phase 1: Core Universal ✅
```python
# Extraction logique universelle
core/
├── intelligence/          # Generic field matching
├── discovery/             # Generic API discovery
└── ontology/              # Generic ontology generation
```

### Phase 2: Premier Pack (E-commerce) ✅
```python
# Extraction logique e-commerce
packs/ecommerce/
├── ecommerce_pack.py      # Pack definition
├── adapters/              # E-commerce adapters
└── transforms/            # E-commerce transformers
```

### Phase 3: Pack Registry ✅
```python
# flexinexus/core/registry.py
class PackRegistry:
    """Registry pour découverte dynamique packs."""

    def __init__(self):
        self._packs: Dict[DomainType, BasePack] = {}

    def register(self, pack: BasePack):
        self._packs[pack.domain] = pack

    def get_pack(self, domain: DomainType) -> BasePack:
        return self._packs.get(domain)

# Usage
registry = PackRegistry()
registry.register(ECommercePack())
registry.register(FinancePack())

pack = registry.get_pack(DomainType.ECOMMERCE)
adapters = pack.get_adapters()
```

### Phase 4: Auto-Discovery (Future) 🔜
```python
# Auto-discovery via entry points
# setup.py
entry_points={
    "flexinexus.packs": [
        "ecommerce = flexinexus.packs.ecommerce:ECommercePack",
        "finance = flexinexus.packs.finance:FinancePack",
    ]
}
```

---

## Pack Development Guidelines

### Creating a New Pack:

1. **Create Pack Directory**
```bash
mkdir -p flexinexus/packs/my_domain
```

2. **Implement Pack Interface**
```python
# my_domain/my_domain_pack.py
class MyDomainPack(BasePack):
    @property
    def domain(self) -> DomainType:
        return DomainType.MY_DOMAIN

    # Implement required methods...
```

3. **Add Adapters**
```python
# my_domain/adapters/
# my_domain/adapters/platform1_adapter.py
```

4. **Register Pack**
```python
# flexinexus/main.py
registry.register(MyDomainPack())
```

5. **Test Pack**
```python
# tests/test_my_domain_pack.py
def test_pack_registration():
    pack = MyDomainPack()
    assert pack.domain == DomainType.MY_DOMAIN
```

---

## Consequences

### Positives:

✅ **Extensibilité Infinie**
- Ajout domaine = créer pack (isolé)
- Zéro impact core ou autres packs

✅ **Contribution Communauté Facilitée**
- Pack = unité contribution claire
- CI/CD par pack possible

✅ **Performance**
- Lazy loading (packs chargés à la demande)
- Code unused pas chargé

✅ **Maintenabilité**
- Modifications ciblées par pack
- Tests isolés par pack

### Négatives (mineures):

⚠️ Complexité initiale (registry, interface)
- **Mitigation**: Documentation complète + exemples

⚠️ Versioning packs
- **Solution**: Semantic versioning par pack

---

## Metrics de Succès

| Métrique | Sans Packs | Avec Packs | Amélioration |
|----------|-----------|------------|--------------|
| **Core LOC** | 10,000+ (avec domaines) | 5,000 (pure universal) | -50% |
| **Coupling** | Fort (interdépendances) | Faible (isolation) | ✅ |
| **Time to Add Domain** | 2-3 semaines | 1 semaine | -50% |
| **Test Isolation** | Difficile | Excellent | ✅ |

---

## Future Extensions

### Planned Packs:

1. **Finance Pack** 🔜
   - Stripe, PayPal, Square
   - Payment transformers
   - Financial validators

2. **Procurement Pack** 🔜
   - BOAMP (France), TED (EU)
   - Public tender transformers
   - Compliance validators

3. **Social Pack** 🔜
   - Twitter, LinkedIn, Instagram
   - Social transformers
   - Engagement metrics

4. **Healthcare Pack** (Exploration)
   - FHIR, HL7 adapters
   - Healthcare validators

---

## Related ADRs

- ADR-001: Core-Packs-Wrappers Architecture
- ADR-002: Bridge Reimplementation Rationale
- ADR-003: Suggestions Module Consolidation

---

## References

- [Plugin Architecture - Martin Fowler](https://martinfowler.com/articles/plugins.html)
- [Extension Points - Microsoft Docs](https://docs.microsoft.com/en-us/visualstudio/extensibility/)
- [Package Design Principles - Robert C. Martin](https://blog.cleancoder.com/uncle-bob/2014/05/12/TheOpenClosedPrinciple.html)

---

**Auteur**: FlexiNexus Product & Engineering
**Reviewers**: CTO, Tech Leads, Community
**Status**: ✅ ACCEPTED & IMPLEMENTED

---

## Appendix: Pack Comparison

### Without Packs (Monolithic):
```python
# All domains in core
core/ecommerce_logic.py    # 2000 lines
core/finance_logic.py      # 1500 lines
core/social_logic.py       # 1000 lines
# → Core balloons to 10,000+ lines
```

### With Packs (Modular):
```python
# Core stays small
core/                      # 5,000 lines (universal only)

# Packs isolated
packs/ecommerce/          # 3,000 lines
packs/finance/            # 2,000 lines
packs/social/             # 1,500 lines
# → Modular, maintainable, extensible ✅
```
