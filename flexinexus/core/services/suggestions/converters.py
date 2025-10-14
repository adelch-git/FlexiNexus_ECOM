"""
Platform-specific converters and helpers (V2 Standalone).

Converts platform API responses to unified Product model.
Zero dependencies on app.core, app.services - imports models from same package.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence

from .models import Product, SlotResponse


# ============================================================================
# Utilities (Inline)
# ============================================================================

def normalize_brand(brand: Optional[str]) -> Optional[str]:
    """
    Normalize brand name.

    Simple normalization: trim, lowercase, None if empty.
    Inline copy from utils.normalizer for standalone V2.
    """
    if not brand:
        return None
    normalized = str(brand).strip()
    if not normalized or normalized.lower() in {"unknown", "n/a", "none", "null"}:
        return None
    return normalized


# ============================================================================
# eBay Converters
# ============================================================================

def ebay_item_to_product(item: Dict[str, Any]) -> Optional[Product]:
    """
    Convert eBay Browse API item to Product model.

    Handles both itemId variants and nested structures.
    """
    item_id = item.get("itemId") or item.get("itemIdStr") or item.get("legacyItemId")
    if not item_id:
        return None

    title = item.get("title") or "Produit"

    # Price extraction
    price_info = item.get("price") or {}
    price_value = price_info.get("value")
    currency = price_info.get("currency") or price_info.get("currencyCode")
    price: Optional[float]
    try:
        price = float(price_value) if price_value is not None else None
    except (TypeError, ValueError):
        price = None

    # Image extraction
    image = None
    image_info = item.get("image")
    if isinstance(image_info, dict):
        image = image_info.get("imageUrl") or image_info.get("url")
    elif isinstance(image_info, list) and image_info:
        first = image_info[0]
        if isinstance(first, dict):
            image = first.get("imageUrl") or first.get("url")

    url = item.get("itemWebUrl") or item.get("itemAffiliateWebUrl") or item.get("itemHref")

    # Rating extraction
    rating = None
    reviews_count = None
    review_info = item.get("reviewRating") or item.get("reviews")
    if isinstance(review_info, dict):
        rating_raw = review_info.get("averageRating") or review_info.get("rating")
        try:
            rating = float(rating_raw) if rating_raw is not None else None
        except (TypeError, ValueError):
            rating = None
        reviews_raw = review_info.get("reviewCount") or review_info.get("count")
        try:
            reviews_count = int(reviews_raw) if reviews_raw is not None else None
        except (TypeError, ValueError):
            reviews_count = None

    # Categories extraction
    categories: List[str] = []
    for cat in item.get("categories") or []:
        if isinstance(cat, dict):
            name = cat.get("categoryName") or cat.get("value")
        else:
            name = str(cat)
        if name and name not in categories:
            categories.append(name)

    # Highlights extraction
    highlights: List[str] = []
    for highlight in item.get("marketingHighlights") or []:
        if isinstance(highlight, dict):
            text = highlight.get("text")
        else:
            text = str(highlight)
        if text:
            highlights.append(text)
    short_desc = item.get("shortDescription")
    if short_desc:
        highlights.append(short_desc)

    # Marketplace extraction
    marketplace = None
    location = item.get("itemLocation")
    if isinstance(location, dict):
        marketplace = location.get("country")
    if marketplace:
        marketplace = str(marketplace).upper()

    return Product(
        asin=str(item_id),
        title=title,
        url=url,
        price=price,
        currency=currency,
        image=image,
        rating=rating,
        reviews_count=reviews_count,
        availability=item.get("availabilityStatus"),
        categories=categories,
        features=highlights,
        marketplace=marketplace or "EBAY",
        brand=normalize_brand(item.get("brand") or item.get("manufacturer")),
    )


def ebay_normalized_to_product(entry: Dict[str, Any]) -> Optional[Product]:
    """
    Convert normalized adapter item to Product.

    Expected keys: id, title, price, currency, image, url, rating.
    Used when adapter returns already-normalized format.
    """
    item_id = entry.get("id")
    if not item_id:
        return None

    price_val = entry.get("price")
    price: Optional[float]
    try:
        price = float(price_val) if price_val is not None else None
    except (TypeError, ValueError):
        price = None

    return Product(
        asin=str(item_id),
        title=entry.get("title") or "Produit",
        url=entry.get("url"),
        price=price,
        currency=entry.get("currency"),
        image=entry.get("image"),
        rating=entry.get("rating"),
        reviews_count=None,
        availability=None,
        categories=[],
        features=[],
        marketplace="EBAY",
        brand=normalize_brand(entry.get("brand")),
    )


# ============================================================================
# Shopify Converters
# ============================================================================

def shopify_entry_to_product(
    entry: Dict[str, Any],
    shop_domain: Optional[str] = None,
    default_currency: str = "EUR"
) -> Optional[Product]:
    """
    Convert Shopify API entry to Product model.

    Handles both GraphQL and REST API responses.
    Supports variants, collections, tags.

    Args:
        entry: Shopify product dict
        shop_domain: Shopify shop domain (e.g., 'myshop.myshopify.com')
        default_currency: Default currency if not in entry
    """
    if not isinstance(entry, dict):
        return None

    pid = entry.get("id") or entry.get("legacyResourceId") or entry.get("handle")
    if not pid:
        return None

    handle = entry.get("handle")

    # Variants extraction (GraphQL or REST format)
    variants = entry.get("variants") or []
    if isinstance(variants, dict):
        variants = variants.get("edges") or []
        variants = [edge.get("node", {}) for edge in variants if isinstance(edge, dict)]
    v0 = variants[0] if variants else {}

    # Price extraction from first variant
    price_raw = v0.get("price")
    compare_raw = v0.get("compareAtPrice") or v0.get("compare_at_price")

    # Images extraction
    images = entry.get("images") or []
    if isinstance(images, dict):
        images = images.get("edges") or []
        images = [edge.get("node", {}) for edge in images if isinstance(edge, dict)]
    image_url = None
    if images:
        node0 = images[0] or {}
        image_url = node0.get("src") or node0.get("url")

    # URL construction
    url = None
    if handle and shop_domain:
        url = f"https://{shop_domain}/products/{handle}"

    # Categories extraction
    categories: List[str] = []
    pt = entry.get("product_type") or entry.get("productType")
    if pt:
        categories.append(pt)

    # Tags extraction
    tags = entry.get("tags") or []
    if isinstance(tags, str):
        tags = [t.strip() for t in tags.split(",") if t.strip()]

    # Collections extraction
    collections = entry.get("collections") or []
    if isinstance(collections, dict):
        collections = collections.get("edges") or []
        collections = [edge.get("node", {}) for edge in collections if isinstance(edge, dict)]
    for col in collections or []:
        try:
            title = col.get("title") or col.get("handle")
            if title and title not in categories:
                categories.append(title)
        except Exception:
            pass

    vendor = normalize_brand(entry.get("vendor"))

    # Availability extraction
    availability = None
    if isinstance(v0, dict):
        available = v0.get("availableForSale")
        if available is True:
            availability = "available"
        elif available is False:
            availability = "unavailable"

    def _to_float(x):
        try:
            return float(x) if x is not None else None
        except Exception:
            return None

    return Product(
        asin=str(pid),
        title=entry.get("title") or "Produit",
        url=url,
        price=_to_float(price_raw),
        compare_at_price=_to_float(compare_raw),
        currency=entry.get("currency") or default_currency,
        image=image_url,
        rating=None,
        reviews_count=None,
        availability=availability,
        categories=categories,
        features=tags if isinstance(tags, list) else [],
        marketplace="SHOPIFY",
        brand=vendor,
    )


# ============================================================================
# Amazon Converters
# ============================================================================

def amazon_entry_to_product(entry: Dict[str, Any]) -> Optional[Product]:
    """
    Convert Amazon PA-API entry to Product model.

    Handles both PA-API v5 and adapter formats.
    """
    try:
        # Amazon adapter returns PAAPI-like dicts; map common fields
        asin = entry.get("ASIN") or entry.get("id")

        # Title extraction (nested or direct)
        title = (entry.get("ItemInfo", {}).get("Title", {}) or {}).get("DisplayValue") if isinstance(entry.get("ItemInfo"), dict) else entry.get("title")

        url = entry.get("DetailPageURL") or entry.get("url")

        # Price extraction (nested or direct)
        price_obj = ((entry.get("Offers", {}).get("Listings", []) or [{}])[0].get("Price", {})) if isinstance(entry.get("Offers"), dict) else {}
        price = price_obj.get("Amount") or entry.get("price")
        currency = price_obj.get("Currency") or entry.get("currency")

        # Image extraction
        image = None
        if isinstance(entry.get("Images"), dict):
            prim = entry["Images"].get("Primary", {})
            image = (prim.get("Large") or prim.get("Medium") or {}).get("URL")
        image = image or entry.get("image")

        # Price conversion
        try:
            price_f = float(price) if price is not None else None
        except Exception:
            price_f = None

        if not asin or not title:
            return None

        return Product(
            asin=str(asin),
            title=str(title),
            url=url,
            price=price_f,
            currency=currency,
            image=image,
            rating=None,
            reviews_count=None,
            availability=None,
            categories=[],
            features=[],
            marketplace="AMAZON",
            brand=None,
        )
    except Exception:
        return None


# ============================================================================
# Helper Functions
# ============================================================================

def determine_persona(slots: SlotResponse) -> Optional[str]:
    """Determine user persona from slots (e.g., 'senior')."""
    if "senior" in slots.constraints:
        return "senior"
    if slots.age is not None and slots.age >= 60:
        return "senior"
    return None


def derive_budget(slots: SlotResponse) -> tuple[Optional[float], Optional[float]]:
    """Derive min/max budget from slots (50% margin)."""
    budget = slots.budget_eur
    if budget is None:
        return None, None
    min_budget = max(0.0, budget * 0.5)
    return min_budget, budget


def apply_price_refresh(target: Product, fresh: Product) -> None:
    """
    Update target product with fresh price/availability data.

    Mutates target in-place.
    """
    for field in ("price", "currency", "availability", "is_prime", "free_returns", "rating", "reviews_count"):
        value = getattr(fresh, field, None)
        if value is not None:
            setattr(target, field, value)

    if fresh.marketplace:
        target.marketplace = fresh.marketplace
    if fresh.url:
        target.url = fresh.url
    if fresh.image and not target.image:
        target.image = fresh.image


def merge_bullets(review_bullets: Sequence[str], base_bullets: Sequence[str], limit: int = 3) -> List[str]:
    """
    Merge review-based bullets with product bullets (deduplicated).

    Prioritizes review bullets, then base bullets.
    """
    merged: List[str] = []
    seen: set[str] = set()

    for source in (review_bullets, base_bullets):
        for item in source:
            snippet = item.strip()
            if not snippet:
                continue
            key = snippet.lower()
            if key in seen:
                continue
            seen.add(key)
            merged.append(snippet)
            if len(merged) >= limit:
                return merged

    return merged


def apply_badges(
    product: Product,
    persona: Optional[str],
    budget_max: Optional[float],
    occasion: Optional[str],
) -> List[str]:
    """
    Generate badges for product (Prime, Senior-friendly, Promo, etc.).

    Returns list of badge strings.
    """
    badges: List[str] = []

    if product.is_prime:
        badges.append("Prime")

    if persona == "senior":
        badges.append("Senior-friendly")

    if budget_max is not None and product.price is not None:
        if product.price <= budget_max:
            badges.append("Sous budget")

    try:
        cap = product.compare_at_price
        p = product.price
        if cap is not None and p is not None and cap > p:
            badges.append("Promo")
    except Exception:
        pass

    if occasion and occasion.lower() in {"noel", "christmas", "xmas"}:
        badges.append("Noël")

    return badges


__all__ = [
    "ebay_item_to_product",
    "ebay_normalized_to_product",
    "shopify_entry_to_product",
    "amazon_entry_to_product",
    "determine_persona",
    "derive_budget",
    "apply_price_refresh",
    "merge_bullets",
    "apply_badges",
]
