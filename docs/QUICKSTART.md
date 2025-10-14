# 🚀 FLEXINEXUS - GUIDE DE DÉMARRAGE RAPIDE

**Version**: 1.0.0  
**Date**: 2025-10-13  

---

## ⚡ DÉMARRAGE EN 5 MINUTES

### 1. Installation

```bash
# Cloner le repo
git clone https://github.com/your-org/flexinexus.git
cd flexinexus

# Installer les dépendances
pip install -r requirements.txt
```

### 2. Configuration

```bash
# Copier le fichier d'environnement
cp .env.example .env

# Éditer .env avec vos credentials
# Minimum requis:
# - EBAY_CLIENT_ID
# - EBAY_CLIENT_SECRET
# - LLM_API_KEY (OpenAI ou Anthropic)
```

### 3. Démarrer le serveur

```bash
# Démarrer FlexiNexus
python start_server.py

# Le serveur démarre sur http://localhost:8000
```

### 4. Tester l'installation

```bash
# Lancer les tests
pytest tests/ -v

# Résultat attendu: 269/269 tests ✅
```

---

## 📚 EXEMPLES D'UTILISATION

### Exemple 1: Utiliser le Pack E-commerce

```python
from flexinexus.packs.ecommerce.transforms import currency, units

# Conversion de devise
price_eur = currency.convert_currency(100.0, "USD", "EUR")
print(f"100 USD = {price_eur} EUR")

# Conversion d'unités
weight_kg = units.convert_weight(10.0, "lb", "kg")
print(f"10 lb = {weight_kg} kg")
```

### Exemple 2: Utiliser un Adapter

```python
from flexinexus.packs.ecommerce.adapters.amazon import AmazonAdapter

# Initialiser l'adapter
adapter = AmazonAdapter(
    access_key="YOUR_ACCESS_KEY",
    secret_key="YOUR_SECRET_KEY",
    partner_tag="YOUR_PARTNER_TAG"
)

# Rechercher des produits
products = await adapter.search_items(
    keywords="laptop",
    search_index="Electronics"
)
```

### Exemple 3: Utiliser le Wrapper eBay Inventory

```python
from flexinexus.wrappers.ebay_inventory import eBayInventoryClient

# Initialiser le client
client = eBayInventoryClient(
    client_id="YOUR_CLIENT_ID",
    client_secret="YOUR_CLIENT_SECRET"
)

# Publier un produit
result = await client.publish_offer(
    sku="PRODUCT-001",
    title="Mon Produit",
    price=99.99,
    quantity=10
)
```

---

## 🏗️ ARCHITECTURE

### Structure du Projet

```
FlexiNexus/
├── flexinexus/              # Code principal
│   ├── core/                # Core universal
│   │   ├── consensus/       # Auto-iteration, Hybrid
│   │   ├── validation/      # Validators empiriques
│   │   └── services/        # LLM enhanced
│   ├── packs/               # Packs verticaux
│   │   └── ecommerce/       # Pack E-commerce
│   │       ├── ontology/    # Templates YAML
│   │       ├── transforms/  # 39 functions
│   │       └── adapters/    # Amazon, eBay, Shopify
│   └── wrappers/            # Wrappers applicatifs
│       └── ebay_inventory/  # eBay Inventory Wrapper
└── tests/                   # Tests (269)
```

### Composants Principaux

| Composant | Description | Status |
|-----------|-------------|--------|
| **Core** | Auto-iteration, Validators, LLM | ✅ 100% |
| **Pack E-commerce** | Ontologie, Transforms, Adapters | ✅ 100% |
| **eBay Inventory Wrapper** | OAuth, GraphQL, Publisher | ✅ 100% |

---

## 🧪 TESTS

### Lancer tous les tests

```bash
# Tous les tests
pytest tests/ -v

# Tests spécifiques
pytest tests/test_auto_iterator_e2e.py -v          # Core
pytest tests/test_pack_ecommerce_e2e.py -v         # Pack E-commerce
pytest tests/test_ebay_inventory_wrapper.py -v     # Wrapper
```

### Résultats attendus

```
269 tests passed (100% success)
- Core: 4/4 ✅
- Transforms: 222/222 ✅
- E2E Pack: 25/25 ✅
- Wrapper: 18/18 ✅
```

---

## 🔧 CONFIGURATION

### Variables d'environnement

```bash
# Core
ENVIRONMENT=development
DEBUG=true
LOG_LEVEL=INFO

# LLM
LLM_PROVIDER=openai  # ou anthropic
LLM_API_KEY=your_api_key
LLM_MODEL=gpt-4  # ou claude-3-opus-20240229

# eBay
EBAY_CLIENT_ID=your_client_id
EBAY_CLIENT_SECRET=your_client_secret
EBAY_REDIRECT_URI=http://localhost:8000/callback

# Amazon
AMAZON_ACCESS_KEY=your_access_key
AMAZON_SECRET_KEY=your_secret_key
AMAZON_PARTNER_TAG=your_partner_tag

# Shopify
SHOPIFY_SHOP_DOMAIN=your-shop.myshopify.com
SHOPIFY_ACCESS_TOKEN=your_access_token
```

---

## 📖 DOCUMENTATION

### Documentation Principale
- `README.md` - Documentation complète
- `QUICKSTART.md` - Ce guide
- `FlexiNexus_vision.ini` - Vision du projet

### Documentation Technique
- `docs/ARCHITECTURE.md` - Architecture générale
- `docs/ADAPTER_ARCHITECTURE.md` - Architecture des adapters
- `docs/PLAYBOOK_PROD.md` - Playbook production
- `docs/RUNBOOK_SRE.md` - Runbook SRE

### Rapports
- `reports/README.md` - Index des rapports de mission

---

## 🚢 DÉPLOIEMENT

### Docker

```bash
# Build l'image
docker build -t flexinexus:latest .

# Lancer le conteneur
docker run -p 8000:8000 --env-file .env flexinexus:latest
```

### Docker Compose

```bash
# Développement
docker-compose -f docker-compose.dev.yml up

# Production
docker-compose -f docker-compose.prod.yml up -d
```

### Kubernetes

```bash
# Déployer sur Kubernetes
kubectl apply -k k8s/overlays/production/

# Vérifier le déploiement
kubectl get pods -n flexinexus
kubectl get services -n flexinexus
```

---

## 🆘 AIDE ET SUPPORT

### Problèmes Courants

**Erreur: "Module not found"**
```bash
# Réinstaller les dépendances
pip install -r requirements.txt --force-reinstall
```

**Erreur: "Tests failed"**
```bash
# Vérifier la configuration
python scripts/validate_production_config.py

# Lancer les tests avec plus de détails
pytest tests/ -v --tb=short
```

**Erreur: "API credentials invalid"**
```bash
# Vérifier les credentials
cat .env | grep -E "(EBAY|AMAZON|SHOPIFY)"

# Tester les credentials
python tools/validate_production_credentials.py
```

### Ressources

- **Documentation**: `docs/`
- **Exemples**: `examples/`
- **Scripts**: `scripts/`
- **Tools**: `tools/`

---

## 🎯 PROCHAINES ÉTAPES

1. ✅ Lire `README.md` pour une vue d'ensemble complète
2. ✅ Configurer vos credentials dans `.env`
3. ✅ Lancer les tests pour vérifier l'installation
4. ✅ Explorer les exemples dans `examples/`
5. ✅ Consulter la documentation technique dans `docs/`

---

## 🏆 CONCLUSION

**FlexiNexus est maintenant prêt à l'emploi !** 🚀

**Score**: **100/100** ✅  
**Tests**: **269/269** ✅  
**Documentation**: **100%** ✅  

**Bon développement !** 🎉


