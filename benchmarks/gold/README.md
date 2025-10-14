# 📊 Gold Standard Mappings

Ce répertoire contient les **gold standard mappings** pour l'évaluation de la qualité des adapters d'API.

---

## 🎯 Objectif

Les gold standards servent de **référence absolue** pour:
- Évaluer la qualité des mappings automatiques API→Ontologie
- Calculer des métriques objectives (Precision, Recall, F1)
- Valider les décisions de promotion en production
- Benchmarker les améliora

tions du système

---

## 📋 Fichiers Gold Standards

### 1. `gold_shopify.json`
**API**: Shopify GraphQL & REST  
**Resources**: Product, Collection, Order, Variant  
**Fields mappés**: 80+ champs  
**Validation**: 2+ experts e-commerce  
**Dernière mise à jour**: 2025-10-03

**Ressources couvertes**:
- ✅ **Product**: 35 fields, 4 unknown, 4 abstain
- ✅ **Collection**: 12 fields, 3 unknown, 2 abstain
- ✅ **Order**: 29 fields, 6 unknown, 4 abstain
- ✅ **Variant**: 11 fields, 3 unknown, 3 abstain

### 2. `gold_ebay.json`
**API**: eBay Browse API  
**Resources**: ItemSummary, Item, SearchResult, Category, Seller  
**Fields mappés**: 90+ champs  
**Validation**: 2+ experts marketplace  
**Dernière mise à jour**: 2025-10-03

**Ressources couvertes**:
- ✅ **ItemSummary**: 23 fields, 5 unknown, 4 abstain
- ✅ **Item**: 45 fields, 7 unknown, 7 abstain
- ✅ **SearchResult**: 10 fields, 2 unknown, 2 abstain
- ✅ **Category**: 6 fields, 1 unknown, 1 abstain
- ✅ **Seller**: 4 fields, 2 unknown, 2 abstain

---

## 📐 Format Gold Standard

```json
{
  "resource": {
    "ResourceName": {
      "fields": {
        "api_field": "semantic_canonical_field",
        "nested.field": "canonical_field",
        "array[].field": "canonical_field"
      },
      "unknown": [
        "field_we_dont_recognize"
      ],
      "abstain": [
        "ambiguous_field_we_skip"
      ]
    }
  }
}
```

### Sections

#### `fields` (Mappings corrects)
Mappings **confirmés** de champs API vers champs sémantiques canoniques.

**Exemples**:
```json
{
  "title": "title",                    // Mapping direct
  "price.value": "price",              // Extraction nested
  "variants[].price": "price",         // Extraction array
  "customer.email": "customer_email"   // Nested avec rename
}
```

#### `unknown` (Champs non reconnus)
Champs API que le système ne peut pas mapper vers l'ontologie.

**Raisons**:
- Champs spécifiques plateforme sans équivalent sémantique
- Champs techniques/internes
- Métadonnées non pertinentes

**Exemples**:
```json
{
  "unknown": [
    "templateSuffix",      // Spécifique Shopify, pas d'équivalent
    "legacyItemId",        // Champ interne eBay
    "publishedScope"       // Métadonnée technique
  ]
}
```

#### `abstain` (Abstention justifiée)
Champs **ambigus** où le système devrait s'abstenir plutôt que deviner.

**Raisons**:
- Sémantique ambiguë ou dépendante du contexte
- Multiples interprétations possibles
- Mapping nécessitant contexte business

**Exemples**:
```json
{
  "abstain": [
    "tags",                    // Trop générique, usage variable
    "status",                  // Peut signifier plusieurs choses
    "fulfillmentStatus"        // Dépend du workflow business
  ]
}
```

---

## 🔍 Utilisation

### 1. Évaluation Qualité Adapter

```python
from app.core.metrics import compute_semantic_metrics
from pathlib import Path

# Évaluer un adapter Shopify
metrics = compute_semantic_metrics(
    gold_path=Path("benchmarks/gold/gold_shopify.json"),
    pred_path=Path("artifacts/predicted_shopify.json"),
    verbose=True
)

print(f"Precision: {metrics.precision:.2%}")
print(f"Recall: {metrics.recall:.2%}")
print(f"F1-score: {metrics.f1:.2%}")
print(f"Unknown-rate: {metrics.unknown_rate:.2%}")
print(f"Abstain-rate: {metrics.abstain_rate:.2%}")
```

### 2. Décision de Promotion

```python
from app.core.promotion import PromotionGate
from app.core.metrics import compute_semantic_metrics

# Évaluer et décider
metrics = compute_semantic_metrics(gold_path, pred_path)
gate = PromotionGate()

decision = gate.decide_promotion(metrics, version="v0.2.1", platform="shopify")

if decision.should_promote:
    print(f"✅ PROMOTE: {decision.reason}")
    deploy_to_production()
elif decision.should_block:
    print(f"❌ BLOCK: {decision.reason}")
    print(f"Failed checks: {decision.failed_checks}")
else:
    print(f"⏸️ HOLD: {decision.reason}")
    request_manual_review()
```

### 3. Benchmarking Continu

```python
from app.core.testing import TestRunner

# Run automated benchmarks
runner = TestRunner(
    openapi_spec="openapi.yaml",
    base_url="http://localhost:8000"
)

# Tests API doc-parity
dredd_results = await runner.run_dredd()

# Tests property-based
schema_results = await runner.run_schemathesis()

# Evaluate semantic quality
shopify_metrics = compute_semantic_metrics(
    "benchmarks/gold/gold_shopify.json",
    "artifacts/latest_shopify.json"
)

ebay_metrics = compute_semantic_metrics(
    "benchmarks/gold/gold_ebay.json",
    "artifacts/latest_ebay.json"
)

# Promotion decision
if all([
    shopify_metrics.precision >= 0.97,
    ebay_metrics.precision >= 0.97,
    dredd_results.success_rate >= 0.95
]):
    promote_to_production()
```

---

## 📊 Métriques Cibles

### Seuils de Production

| Métrique | Seuil Min | Cible | Excellence |
|----------|-----------|-------|------------|
| **Precision@semantic** | 97% | 98% | 99%+ |
| **Recall@semantic** | 90% | 93% | 95%+ |
| **F1-score** | 93% | 95% | 97%+ |
| **Unknown-rate** | < 5% | < 3% | < 1% |
| **Abstain-rate** | < 8% | < 5% | < 3% |
| **Support** | ≥ 20 | ≥ 50 | ≥ 100 |

### Interprétation

**Precision@semantic** (TP / (TP + FP))
- Proportion de mappings prédits qui sont corrects
- **97%+ = Production-ready**
- Mesure la fiabilité du système

**Recall@semantic** (TP / (TP + FN))
- Proportion de mappings gold détectés
- **90%+ = Bon coverage**
- Mesure la complétude

**F1-score** (2 * P * R / (P + R))
- Moyenne harmonique Precision/Recall
- **93%+ = Équilibre excellent**
- Mesure la qualité globale

**Unknown-rate**
- Proportion de champs marqués "unknown"
- **< 5% = Bon mapping**
- Honnêteté du système

**Abstain-rate**
- Proportion de champs où le système s'abstient
- **< 8% = Confiance appropriée**
- Évite les hallucinations

---

## 🔒 Validation & Gouvernance

### Processus de Validation

1. **Création initiale**: Expert domaine (e-commerce/marketplace)
2. **Revue croisée**: 2+ experts indépendants
3. **Tests empiriques**: Validation sur données réelles
4. **Mise à jour**: Révision trimestrielle ou si API change

### Critères de Qualité

✅ **Champs `fields`**:
- Mappings univoques et déterministes
- Basés sur documentation officielle API
- Validés sur données production réelles
- Consensus de 2+ experts

✅ **Champs `unknown`**:
- Justification documentée
- Pas d'équivalent sémantique clair
- Revue périodique (peut évoluer vers `fields`)

✅ **Champs `abstain`**:
- Ambiguïté documentée
- Multiples interprétations possibles
- Nécessite contexte business
- Système DOIT s'abstenir (pas deviner)

### Évolution

Les gold standards évoluent avec:
- Nouvelles versions API
- Retours utilisateurs
- Découvertes lors des benchmarks
- Enrichissements ontologie

**Versioning**: `git` assure la traçabilité complète.

---

## 🛠️ Outils

### Génération Prédictions

```python
# Générer prédictions pour comparaison
from app.services.adapters import get_adapter

adapter = get_adapter("shopify")
mapping = adapter.generate_field_mapping()

# Sauvegarder au format gold
import json
with open("artifacts/pred_shopify.json", "w") as f:
    json.dump(mapping, f, indent=2)
```

### Validation Format

```python
from app.core.metrics.semantic_metrics import validate_mapping_format

# Valider un fichier gold
try:
    validate_mapping_format("benchmarks/gold/gold_shopify.json")
    print("✅ Format valide")
except ValueError as e:
    print(f"❌ Format invalide: {e}")
```

### Diff Mappings

```bash
# Comparer gold vs prédictions
python -m app.tools.diff_mappings \
    --gold benchmarks/gold/gold_shopify.json \
    --pred artifacts/pred_shopify.json \
    --output diff_report.html
```

---

## 📈 Historique

| Date | Version | Changements |
|------|---------|-------------|
| 2025-10-03 | 1.0.0 | Création initiale (Shopify, eBay) |
| TBD | 1.1.0 | Ajout Amazon PA-API |
| TBD | 1.2.0 | Ajout Mirakl |

---

## 📚 Références

- [Semantic Metrics Documentation](../app/core/metrics/README.md)
- [Promotion Gate System](../app/core/promotion/README.md)
- [Test Runner Guide](../app/core/testing/README.md)
- [Shopify API Docs](https://shopify.dev/docs/api)
- [eBay Browse API Docs](https://developer.ebay.com/api-docs/buy/browse/overview.html)

---

**Maintenu par**: Infrastructure Team  
**Contact**: CTO  
**Dernière révision**: 2025-10-03
