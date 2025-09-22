# Gift Genie

Assistant d'achat intelligent capable de transformer une demande en langage naturel en recommandations de produits adaptées. Le moteur combine ontologies, RAG et API partenaires pour couvrir les cas d'usage cadeaux et achats personnels.

## Objectif du projet
- Comprendre les besoins exprimés en français courant et cartographier les intentions sur une ontologie produit.
- Proposer des recommandations pertinentes, argumentées et actionnables (prix, disponibilité, badges contextuels).
- Réduire le coût des intégrations catalogue grâce à un pré-index partiel, du caching agressif et des mises à jour ciblées.

## Public cible
- Acheteurs qui veulent gagner du temps pour leurs propres besoins produits.
- Personnes à la recherche d'idées cadeaux personnalisées selon l'occasion et le budget.
- Utilisateurs souhaitant suivre des variations de prix ou être notifiés lors du retour en stock d'un produit.

## Fonctionnalités principales
- Recommandations intelligentes via LLM + ontologie (ex: "cadeau pour ma mère qui aime le jardinage").
- Mode "cadeau" avec suggestions saisonnières, packaging festif ou variantes premium.
- Surveillance de prix et notifications (alertes sur seuils de prix ou retour stock).
- Intégration Amazon PA-API (MVP) avec extension future vers eBay, Etsy, etc.

## Architecture technique
- Extraction des slots par LLM, normalisation via ontologie, puis scoring des candidats.
- RAG sur fiches produits/avis pour enrichir les recommandations et produire des résumés.
- PA-API comme source catalogue: SearchItems pour l'index, GetItems pour prix/stock.
- Cache hybride (Redis + mémoire) structuré par plateformes/concepts pour limiter la latence.

## Scalabilité et extensions futures
- Ontologies dédiées par marketplace (`ontology/amazon`, `ontology/ebay`, ...).
- Ajout d'API partenaires ou de flux marchands pour élargir la couverture produit.
- Personnalisation par saisonnalité, personas ou listes de souhaits persistantes.

## Pipeline de recommandation

### Personne ne scanne 350M de produits en temps réel
- Aucun moteur ne parcourt tout un catalogue à chaque requête.
- On réduit l'espace de recherche via ontologie + filtres pour ne garder qu'une fraction des produits.
- Les données volatiles (prix, stocks) ne sont rafraîchies qu'au moment où l'on affiche le produit.

**Exemple** : "Cadeau pour mon père, 75 ans, pêche et caviar" -> catégories "Fishing" et "Caviar", filtres "lightweight", "ergonomic", exclusion "heavy duty". On passe de 350M de produits à quelques milliers (>= 99,9 % de réduction).

### Étape 1 : Réduire l'espace de recherche avec l'ontologie
- Slots LLM -> concepts (pêche, caviar, senior, Noël...).
- Concepts -> catégories cibles + mots-clés + règles (poids max, ergonomie...).
- On ne requête que ces familles, pas tout le catalogue.

### Étape 2 : Pré-indexer uniquement les produits pertinents
1. Job nocturne/hebdomadaire :
   - PA-API Search sur les top 100-1 000 produits par catégorie cible.
   - Stocker métadonnées statiques (titre, description, image, URL) en Redis/Postgres.
2. Mise à jour des données volatiles (prix/stock) à la demande via PA-API GetItems.

```python
response = paapi.search_items(
    keywords="fishing rod lightweight",
    category="Sports & Outdoors > Fishing",
    min_rating=4.5,
    max_results=100,
)
```

### Étape 3 : Cache agressif + RAG "lazy"

| Donnée | Stratégie | Exemple |
| --- | --- | --- |
| Catégories | Cache long (24h-7j) | Nœuds "Fishing", "Caviar" |
| Produits "Hot" | Cache court (1h-24h) | Top 100 cannes à pêche légères |
| Prix/Stocks | Jamais en cache -> API à la demande | Vérifié au clic utilisateur |
| Avis/RAG | Résumés pré-calculés (1x/jour) | "90 % des avis parlent de confort" |

Avantage : 99 % des requêtes restent dans le cache ; 1 % déclenche un appel API (prix/stocks).

### Étape 4 : Gérer les mises à jour en temps réel
- Prix/stocks : récupérer à la volée via `paapi.get_items` pour les produits affichés.
- Nouveaux produits : cron quotidien qui met à jour le cache pour les familles prioritaires.

```python
def get_real_time_price(asin):
    return paapi.get_items(asin_list=[asin])[0].price
```

### Étape 5 : Optimiser coûts et latence
- Batching PA-API : 1 appel pour récupérer prix/stocks des 3-9 produits affichés.
- Fallback gracieux : afficher les données cachées si PA-API est en erreur (avec notice prix).

```python
def get_prices(asins):
    return paapi.get_items(asin_list=asins)
```

### Architecture finale simplifiée
- Utilisateur -> requête (ex. "cadeau père pêche & caviar").
- LLM/Ontologie -> catégories, filtres.
- Cache Redis -> 5 000 produits pré-sélectionnés.
- PA-API -> rafraîchit prix/stocks pour 3 produits affichés.
- UI -> affiche paniers + prix temps réel.

## Opérations admin et préchauffage
- `backend/app/admin/preheat.py` expose `POST /admin/preheat` (activé quand `ENABLE_ADMIN=true`).
- Corps possible :

```json
{
  "concepts": ["peche", "gastronomie_de_luxe"],
  "platform": "amazon",
  "limit": 200,
  "dry_run": false
}
```

- Si la liste `concepts` est vide, l'API utilise `PREHEAT_CONCEPTS` de l'environnement.
- Résultat : liste détaillée par concept, avec compteurs `fetched` et `stored`, ainsi qu'un résumé global.
- Le service `app/services/preheat.py` pilote la recherche PA-API, applique la limite (`PREHEAT_TOP_N`) puis hydrate `CatalogCache` (Redis + mémoire).

## Modifications concrètes à appliquer
- Dossiers par plateforme :
  - `ontology/{amazon,ebay}/` et `generated/{amazon,ebay}/` pour isoler taxonomies et attributs.
- Clés Redis & TTL :
  - `cat:{platform}:{concept}` -> SET d'IDs (TTL 24h).
  - `prod:{platform}:{id}` -> JSON statique (TTL 24-48h).
  - `price:{platform}:{id}` -> prix/stock (TTL 5-15 min).
  - `hot:{platform}` -> liste circulaire des IDs populaires.
- Jobs d'indexation (FastAPI + APScheduler/Celery) :
  - `/admin/preheat` reconstruit le cache pour 20-40 familles.
  - Préheat : Search API (pages 1-2), filtres qualité (rating >= 4.2, reviews >= 50), écriture `prod:*`, `cat:*`, génération `generated/{platform}/keywords.yml`.
- Runtime :
  - Avant appel live, tenter `SMEMBERS cat:*`; si faible volume -> fallback API live puis hydratation cache.
  - Batcher `get_items` (3-9 IDs) + écriture `price:*` TTL court.

## To-Do prioritaire
1. Script de pré-index (`backend/app/admin/preheat.py`) : Search API + filtrage qualité + hydratation Redis + extraction mots-clés.
2. Endpoint admin protégé `POST /admin/preheat` : `{ "platform": "amazon", "concepts": ["peche"], "N": 200 }` -> lance `preheat()`.
3. Ajustement runtime : lecture cache avant fallback API + hydratation cache.
4. Fonction batch prix/stock (`services/paapi_client.py`) : `get_items(ids: List[str])` + écriture `price:*` TTL court.
5. Paramétrage `.env` :
   - `PREHEAT_CONCEPTS=peche,gastronomie_de_luxe,photo_debutant,livres_beaux_arts`
   - `PREHEAT_TOP_N=200`
   - `PREHEAT_CRON=0 3 * * *`
   - `PRICE_TTL_SECONDS=900`
   - `PROD_TTL_SECONDS=86400`

## Acceptation / métriques cibles
- `/admin/preheat` < 60 s, >= 150 produits en cache par concept.
- `/suggestions` (père 75 ans, pêche & caviar, 150 EUR) :
  - Cache chaud -> réponse sans appel API.
  - Cache froid -> 1-2 appels, réponse < 2,5 s, puis 100 % cache.
- p95 latence :
  - Cache chaud < 300-500 ms.
  - Cache froid < 2,0-2,5 s.
- Hit rate cache après warm-up >= 60 %.
- Coûts API : quelques centaines d'appels/jour max.

## Implémentation de référence

```python
import boto3
from datetime import datetime
import json
import redis

REDIS = redis.Redis(host="localhost", port=6379, db=0)
CATEGORIES = {
    "peche": {"node_id": "340862011", "filters": ["lightweight", "ergonomic"]},
    "caviar": {"node_id": "16310101", "filters": ["gift set", "premium"]},
}

def update_category_cache(category_name: str, config: dict) -> None:
    paapi = boto3.client("pa-api")  # Remplacer par client PA-API réel
    response = paapi.search_items(
        keywords=" ".join(config["filters"]),
        category=config["node_id"],
        min_rating=4.5,
        max_results=100,
    )

    for product in response.items:
        REDIS.set(
            f"product:{product.asin}",
            json.dumps(
                {
                    "asin": product.asin,
                    "title": product.title,
                    "description": product.description,
                    "category": category_name,
                    "last_updated": datetime.now().isoformat(),
                }
            ),
            ex=86400,
        )

def preheat() -> None:
    for name, cfg in CATEGORIES.items():
        update_category_cache(name, cfg)
```

```python
from fastapi import FastAPI
import json
import redis

app = FastAPI()
redis_client = redis.Redis(host="localhost", port=6379, db=0)

@app.get("/recommander")
def recommander(requete: str):
    entites = {"interets": ["peche"], "age": 75}

    produits = []
    for asin in redis_client.keys("product:*"):
        product = json.loads(redis_client.get(asin))
        if product["category"] in entites["interets"]:
            produits.append(product)

    asins = [p["asin"] for p in produits]
    prix = get_prices(asins)

    return {"produits": [{**p, "price": prix[p["asin"]]} for p in produits]}
```

## Configuration
- Copier `.env.example` en `.env` puis renseigner les variables critiques (`PAAPI_ACCESS_KEY`, `PAAPI_SECRET`, `ASSOCIATE_TAG`, `REDIS_URL`).
- `ENABLE_ADMIN=true` pour exposer `/admin/*` en environnement sécurisé seulement.
- `PREHEAT_CONCEPTS` et `PREHEAT_TOP_N` contrôlent la largeur du cache catalogue.

## eBay (Sandbox)
1. **Configurer `.env`** : renseignez `EBAY_CLIENT_ID`, `EBAY_CLIENT_SECRET`, positionnez `DEFAULT_PLATFORM=ebay` et `ENABLE_ADMIN=true`. Laissez `PAAPI_*` vides si vous ne testez qu'eBay.
2. **Vérifier l'authentification** : obtenez un token sandbox avec :
   ```bash
   curl -X POST https://api.sandbox.ebay.com/identity/v1/oauth2/token \
     -u "$EBAY_CLIENT_ID:$EBAY_CLIENT_SECRET" \
     -H "Content-Type: application/x-www-form-urlencoded" \
     -d "grant_type=client_credentials&scope=https://api.ebay.com/oauth/api_scope"
   ```
3. **Chauffer le cache** : une fois Redis démarré, lancez :
   ```bash
   curl -X POST "http://localhost:8000/admin/preheat?platform=ebay&concepts=peche&top_n=50"
   ```
   Les produits sont stockés sous `prod:ebay:{itemId}` et les ensembles concepts sous `cat:ebay:{concept}`.
4. **Tester les suggestions** :
   ```bash
   curl -X POST "http://localhost:8000/api/v1/suggestions/?platform=ebay" \
     -H "Content-Type: application/json" \
     -d '{"query": "cadeau pour mon pere de 75 ans qui aime la peche et le caviar", "mode": "gift"}'
   ```
   La réponse inclut 3 recommandations eBay (avec `timings_ms.ebay_ms` si un appel live a eu lieu).

## Outils
- `python tools/generate_from_amazon.py --dry-run` : tester la génération depuis PA-API sans écrire les fichiers.
- `python tools/generate_from_amazon.py` : régénérer `generated/amazon/*` une fois les clés Amazon actives.

## Tests
```bash
python -m pytest -q
```

## MVP vocal & interpréteur en temps réel

### Parcours rapide
1. **Frontend voix (Next.js)** – ouvrez `http://localhost:3000/voice` après `npm run dev` : la page `frontend/app/voice/page.js` exploite Web Speech API, rafraîchit les prix via FastAPI et enrichit les bullets avec le RAG.
2. **Frontend statique instantané** – servez `frontend/public/voice/index.html` (ou ouvrez-le directement dans Chrome/Edge). Vous pouvez y saisir l’URL de l’API déployée avant de cliquer sur `🎤 Parler`.
3. **Backend FastAPI** – déployez `curateur-cadeaux/backend/app/main.py` sur Railway/PythonAnywhere. Utilisez `uvicorn app.main:app --host 0.0.0.0 --port $PORT` et exportez les variables `.env` (`PAAPI_*`, `REDIS_URL`, etc.).
4. **Connexion** – définissez `NEXT_PUBLIC_API_BASE_URL` côté frontend ou saisissez l’URL dans la version statique pour pointer vers l’API déployée.
5. **Tests utilisateurs** – récoltez 5 à 10 retours oraux : analysez la latence (`price_ms`, `total_ms`) et ajustez ontologie/politiques.

### Scénarios de test recommandés
| Requête vocale | Réponse attendue |
| --- | --- |
| "Trouve un cadeau pour mon père de 75 ans qui aime la pêche." | 3 recommandations cohérentes (cannes légères, accessoires seniors, coffrets liés) avec badges « Sous budget » et bullets RAG. |
| "Je veux un week-end romantique à Venise pour 2 personnes." | Note d’indisponibilité actuelle + piste d’amélioration (catalogue voyages à intégrer). |

### Limites & contournements
| Limite gratuite | Alternative payante | Coût indicatif |
| --- | --- | --- |
| Web Speech API indisponible sur iOS/Safari mobile | AssemblyAI ou Deepgram (API REST) | 0–50 €/mois |
| Modèle offline Vosk volumineux | Google Speech-to-Text (latence faible) | 0–20 €/mois (crédits gratuits) |
| Voix robotique (eSpeak) | Google TTS / Amazon Polly | 0–10 €/mois |

### Conseils de production
- Activez Redis pour bénéficier du cache prix TTL court (`price:{platform}:{asin}`) et surveillez le taux de hit.
- Ajoutez une surveillance des erreurs micro côté front (already handled via `formatMicroError`).
- Journalisez `request.state.timings` pour mesurer la valeur apportée par le rafraîchissement `GetItems`.
- Préparez une offre mobile en branchant une API STT cloud lorsque vous dépasserez les limites navigateur.
