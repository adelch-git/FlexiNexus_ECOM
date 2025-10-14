# E-commerce Pack - Services Layer

## Overview

Shared business logic services for the e-commerce vertical. These services can be used by any e-commerce wrapper (Gift Genie, eBay Inventory, future wrappers).

## Architecture

```
FlexiNexus
├── Core (Universal APIs)
│   ├── Adapters
│   ├── Discovery
│   └── Ontology
├── Packs (Vertical-specific)
│   └── E-commerce Pack
│       ├── Adapters (Amazon, eBay, Shopify)
│       └── Services ⭐ YOU ARE HERE
│           ├── ranking_service.py
│           ├── scoring_service.py
│           └── personalized_ranking_service.py (coming soon)
└── Wrappers (Applications)
    ├── Gift Genie
    ├── eBay Inventory
    └── Future wrappers

```

## Available Services

### 1. Ranking Service (`ranking_service.py`)

**Purpose**: Composite product ranking with configurable weights.

**Features**:
- Multiple scoring dimensions (semantic, quality, persona, budget, popularity, availability)
- Configurable weights via `CompositeWeights`
- Persona-based scoring (senior, teenager, professional, etc.)
- Budget constraints handling
- Normalized scoring (0-1 range)

**Usage**:

```python
from flexinexus.packs.ecommerce.services import rank_products, CompositeWeights

# Quick ranking with defaults
ranked_products = rank_products(
    recommendations,
    persona="senior",
    budget_min=20.0,
    budget_max=100.0
)

# Custom weights
ranked_products = rank_products(
    recommendations,
    weights=CompositeWeights(
        semantic=0.5,  # 50% relevance
        quality=0.3,   # 30% quality
        persona=0.1,   # 10% persona fit
        budget=0.1     # 10% budget fit
    ),
    persona="professional",
    budget_max=500.0
)

# Advanced: use ProductRanker class
from flexinexus.packs.ecommerce.services import ProductRanker

ranker = ProductRanker(weights=custom_weights)
context = {
    'persona': 'teenager',
    'budget_min': 10.0,
    'budget_max': 50.0
}
ranked = ranker.rank(recommendations, context)
```

**Scoring Functions**:
- `score_quality()` - Rating and reviews count
- `score_persona()` - Target audience fit
- `score_budget()` - Price constraints
- `score_popularity()` - Review count (logarithmic scale)
- `score_availability()` - URL, price, image presence

### 2. Scoring Service (`scoring_service.py`)

**Purpose**: Granular product attribute scoring.

**Features**:
- Individual attribute scoring functions
- Composable strategies
- Market price comparison
- Brand reputation scoring
- Category relevance scoring

**Usage**:

```python
from flexinexus.packs.ecommerce.services import ProductScorer

scorer = ProductScorer()

# Individual scores
quality_score = scorer.score_quality(product)
availability_score = scorer.score_availability(product)
price_score = scorer.score_price_competitiveness(
    product,
    market_average=50.0,
    market_min=30.0,
    market_max=80.0
)

# All scores at once
all_scores = scorer.score_all(product, market_average=50.0)
# Returns: {
#     'quality': 0.85,
#     'availability': 1.0,
#     'category_relevance': 0.75,
#     'brand_reputation': 0.8,
#     'price_competitiveness': 0.9
# }
```

**Scoring Functions**:
- `score_quality()` - Rating × reviews confidence
- `score_availability()` - Product completeness
- `score_price_competitiveness()` - Market price comparison
- `score_category_relevance()` - Category matching
- `score_brand_reputation()` - Known brands database
- `score_freshness()` - Product recency (future)

### 3. Personalized Ranking Service (Coming Soon)

**Purpose**: User-specific ranking with learning.

**Features** (planned):
- User profiling
- Click-through rate tracking
- A/B testing support
- Collaborative filtering
- Context-aware ranking

## Migration from Gift Genie

### Before (Gift Genie-specific)

```python
# Old code in Gift Genie wrapper
from wrappers.gift_genie.engine.ranker import apply_composite_scores, CompositeWeights

recommendations = apply_composite_scores(
    recommendations,
    weights=CompositeWeights(),
    persona="senior",
    budget_min=20.0,
    budget_max=100.0
)
```

### After (E-commerce Pack services)

```python
# New code using Pack services
from flexinexus.packs.ecommerce.services import apply_composite_scores, CompositeWeights

recommendations = apply_composite_scores(
    recommendations,
    weights=CompositeWeights(),
    persona="senior",
    budget_min=20.0,
    budget_max=100.0
)
```

**Benefits**:
- ✅ Same API, no code changes needed
- ✅ Services now available to ALL e-commerce wrappers
- ✅ Centralized maintenance
- ✅ Improved and extended functionality

## Use Cases

### Gift Genie Wrapper

```python
from flexinexus.packs.ecommerce.services import rank_products, CompositeWeights

# Gift recommendations with persona-based ranking
ranked_gifts = rank_products(
    gift_recommendations,
    weights=CompositeWeights(semantic=0.5, quality=0.2, persona=0.2, budget=0.1),
    persona="senior",
    budget_min=slots.budget_eur * 0.5,
    budget_max=slots.budget_eur
)
```

### eBay Inventory Wrapper

```python
from flexinexus.packs.ecommerce.services import ProductScorer

# Score inventory items for marketplace mapping
scorer = ProductScorer()

for item in inventory_items:
    quality = scorer.score_quality(item)
    availability = scorer.score_availability(item)

    # Higher quality items get priority for mapping
    if quality >= 0.8 and availability >= 0.9:
        priority_items.append(item)
```

### Future Shopify Inventory Wrapper

```python
from flexinexus.packs.ecommerce.services import rank_products

# Rank products for storefront recommendations
bestsellers = rank_products(
    products,
    weights=CompositeWeights(quality=0.4, popularity=0.4, availability=0.2)
)
```

## Configuration

### Custom Weights

```python
from flexinexus.packs.ecommerce.services import CompositeWeights

# Prioritize quality and availability
quality_focused = CompositeWeights(
    semantic=0.3,
    quality=0.4,
    popularity=0.1,
    availability=0.2,
    persona=0.0,  # Disable persona scoring
    budget=0.0    # Disable budget scoring
)

# Normalize weights to sum to 1.0
normalized = quality_focused.normalize()
```

### Custom Persona Hints

```python
persona_hints = {
    "senior": ["lightweight", "ergonomic", "simple", "comfortable", "easy"],
    "teenager": ["trendy", "gaming", "social", "tech", "cool"],
    "professional": ["business", "professional", "office", "executive"],
    "athlete": ["sport", "fitness", "performance", "athletic", "durable"],
}

from flexinexus.packs.ecommerce.services import rank_products

ranked = rank_products(
    recommendations,
    persona="athlete",
    persona_hints=persona_hints
)
```

## Testing

### Unit Tests

```bash
pytest tests/test_ranking_service.py -v
pytest tests/test_scoring_service.py -v
```

### Integration Tests

```bash
# Test with Gift Genie wrapper
pytest tests/test_gift_genie_engine.py -v

# Test with eBay Inventory wrapper
pytest tests/test_ebay_inventory_ranking.py -v
```

## Performance

- **Ranking 100 products**: < 10ms
- **Scoring single product**: < 1ms
- **Memory overhead**: Minimal (stateless functions)

## Extending Services

### Adding New Scoring Function

```python
# In scoring_service.py

def score_sustainability(product: Product) -> float:
    """Score product sustainability/eco-friendliness."""
    keywords = ["eco", "sustainable", "recycled", "organic", "green"]
    text = " ".join([product.title, *product.features]).lower()

    matches = sum(1 for kw in keywords if kw in text)
    return matches / len(keywords) if keywords else 0.5
```

### Adding New Ranking Weight

```python
# In ranking_service.py

@dataclass
class CompositeWeights:
    semantic: float = 0.4
    quality: float = 0.2
    persona: float = 0.1
    budget: float = 0.1
    popularity: float = 0.05
    availability: float = 0.05
    sustainability: float = 0.1  # NEW!
```

## Roadmap

- [x] **Phase 3.1**: Basic ranking and scoring services
- [ ] **Phase 3.2**: Personalized ranking service
- [ ] **Phase 3.3**: Predictive cache service
- [ ] **Phase 3.4**: Attribute discovery service
- [ ] **Phase 3.5**: A/B testing framework

## Support

For questions or issues with E-commerce Pack services:
1. Check this README
2. Review service docstrings
3. Check test files for examples
4. Review Git Genie migration for reference

---

**E-commerce Pack Services** - Reusable business logic for all e-commerce wrappers
*Version: 1.0.0*
