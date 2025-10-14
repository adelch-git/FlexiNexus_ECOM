"""
Ontology mapping for V2 suggestions (Standalone).

Features:
- Interest → eBay keywords mapping
- Occasion → search enhancements
- Relation/Age → persona preferences
- Constraints → search filters
- Query enhancement with ontology

Zero dependencies on app.services.ontology.
"""

from __future__ import annotations

import logging
from typing import Dict, List, Optional, Set

from .models import SlotResponse

logger = logging.getLogger("app.routers_v2.suggestions.ontology")


# ============================================================================
# Interest Mapping (French → eBay Keywords)
# ============================================================================

INTEREST_KEYWORDS: Dict[str, List[str]] = {
    # Food & Beverage
    "vin": ["wine", "wine accessories", "wine gift set", "wine opener", "wine decanter"],
    "cuisine": ["cooking", "kitchen gadget", "chef", "cookware", "culinary"],
    "gastronomie": ["gourmet", "food gift basket", "specialty food", "delicacy"],
    "café": ["coffee", "espresso", "coffee maker", "coffee gift"],
    "thé": ["tea", "tea set", "tea gift", "infuser"],

    # Technology
    "tech": ["electronics", "gadget", "smart device", "tech accessory"],
    "informatique": ["computer", "laptop accessory", "PC", "software"],
    "gaming": ["video game", "gaming", "console", "gamer"],
    "photo": ["camera", "photography", "photo accessory", "lens"],
    "smartphone": ["phone accessory", "mobile", "smartphone case"],

    # Sports & Fitness
    "sport": ["sports equipment", "fitness", "athletic gear", "workout"],
    "fitness": ["fitness equipment", "gym", "exercise", "workout gear"],
    "vélo": ["bicycle", "cycling", "bike accessory", "cycling gear"],
    "course": ["running", "jogging", "runner", "marathon"],
    "yoga": ["yoga mat", "yoga", "meditation", "wellness"],
    "randonnée": ["hiking", "outdoor", "camping", "trekking"],

    # Arts & Culture
    "lecture": ["book", "reading", "novel", "literature", "bookmark"],
    "musique": ["music", "musical instrument", "headphones", "speaker"],
    "art": ["art supplies", "painting", "drawing", "craft"],
    "photographie": ["camera", "photography", "photo equipment"],
    "cinéma": ["movie", "film", "cinema", "blu-ray"],

    # Hobbies
    "jardinage": ["garden", "gardening", "plant", "seeds", "garden tool"],
    "bricolage": ["DIY", "tool", "handyman", "workshop"],
    "couture": ["sewing", "fabric", "sewing machine", "craft"],
    "tricot": ["knitting", "yarn", "knitting needle", "crochet"],
    "peinture": ["painting", "paint", "canvas", "art supplies"],

    # Lifestyle
    "voyage": ["travel", "luggage", "travel accessory", "suitcase"],
    "mode": ["fashion", "clothing", "style", "accessory"],
    "beauté": ["beauty", "cosmetics", "skincare", "makeup"],
    "bien-être": ["wellness", "self-care", "relaxation", "spa"],
    "décoration": ["home decor", "decoration", "interior", "home accessory"],

    # Entertainment
    "jeux": ["games", "board game", "puzzle", "card game"],
    "collection": ["collectible", "collector", "rare", "limited edition"],
    "animaux": ["pet", "dog", "cat", "pet accessory"],

    # Professional
    "travail": ["office", "desk accessory", "professional", "workspace"],
    "écriture": ["writing", "pen", "notebook", "stationery"],
}


# ============================================================================
# Occasion Mapping (French → Keywords)
# ============================================================================

OCCASION_KEYWORDS: Dict[str, List[str]] = {
    "noel": ["christmas", "holiday", "xmas", "festive", "winter gift"],
    "anniversaire": ["birthday", "anniversary", "celebration", "party"],
    "fetes": ["celebration", "party", "festive", "special occasion"],
    "none": [],
}


# ============================================================================
# Relation Mapping (French → Persona)
# ============================================================================

RELATION_KEYWORDS: Dict[str, List[str]] = {
    "pere": ["dad", "father", "men", "masculine", "him"],
    "mere": ["mom", "mother", "women", "feminine", "her"],
    "ami": ["friend", "friendship", "buddy", "pal"],
    "soi": ["personal", "for me", "self"],
    "autre": [],
}


# ============================================================================
# Age-Based Personas
# ============================================================================

def get_age_persona_keywords(age: Optional[int]) -> List[str]:
    """
    Get persona keywords based on age.

    Args:
        age: Age in years (None = no age-based filtering)

    Returns:
        List of persona keywords
    """
    if age is None:
        return []

    if age < 13:
        return ["kids", "children", "child", "youth"]
    elif age < 18:
        return ["teen", "teenager", "young", "youth"]
    elif age < 30:
        return ["young adult", "millennial"]
    elif age < 50:
        return ["adult", "middle age"]
    elif age < 65:
        return ["mature", "experienced"]
    else:
        return ["senior", "elderly", "retirement", "age-friendly"]


# ============================================================================
# Constraint Mapping
# ============================================================================

CONSTRAINT_KEYWORDS: Dict[str, List[str]] = {
    "senior": ["easy to use", "large print", "senior-friendly", "simple", "accessible"],
    "eco-friendly": ["sustainable", "eco", "green", "organic", "recycled", "environmentally friendly"],
    "budget": ["affordable", "cheap", "value", "economical", "low price"],
    "premium": ["luxury", "premium", "high-end", "quality", "exclusive"],
    "compact": ["small", "compact", "portable", "mini", "travel-size"],
    "durable": ["durable", "long-lasting", "quality", "sturdy", "robust"],
}


# ============================================================================
# Query Enhancement
# ============================================================================

def enhance_query_with_ontology(
    query: str,
    slots: Optional[SlotResponse] = None,
    max_keywords: int = 10,
) -> str:
    """
    Enhance user query with ontology mappings.

    Args:
        query: Original user query
        slots: Extracted slots (relation, age, interests, etc.)
        max_keywords: Maximum keywords to include

    Returns:
        Enhanced query string
    """
    if not slots:
        return query

    keywords: Set[str] = set()

    # Add original query words (filtered)
    query_words = query.lower().split()
    stopwords = {"le", "la", "les", "un", "une", "des", "pour", "avec", "de", "du", "et", "ou", "mon", "ma"}
    for word in query_words:
        if len(word) >= 3 and word not in stopwords:
            keywords.add(word)

    # Add interest keywords (most important)
    if slots.interests:
        for interest in slots.interests[:3]:  # Top 3 interests
            interest_lower = interest.lower()
            if interest_lower in INTEREST_KEYWORDS:
                # Add top 2 keywords per interest
                keywords.update(INTEREST_KEYWORDS[interest_lower][:2])

    # Add occasion keywords
    if slots.occasion and slots.occasion != "none":
        if slots.occasion in OCCASION_KEYWORDS:
            keywords.update(OCCASION_KEYWORDS[slots.occasion][:2])

    # Add relation keywords
    if slots.relation and slots.relation != "autre":
        if slots.relation in RELATION_KEYWORDS:
            keywords.update(RELATION_KEYWORDS[slots.relation][:1])

    # Add age persona keywords
    if slots.age:
        age_keywords = get_age_persona_keywords(slots.age)
        keywords.update(age_keywords[:1])

    # Add constraint keywords
    if slots.constraints:
        for constraint in slots.constraints[:2]:  # Top 2 constraints
            constraint_lower = constraint.lower()
            if constraint_lower in CONSTRAINT_KEYWORDS:
                keywords.update(CONSTRAINT_KEYWORDS[constraint_lower][:2])

    # Build enhanced query
    keywords_list = list(keywords)[:max_keywords]
    enhanced = " ".join(keywords_list)

    logger.debug(f"Query enhancement: '{query}' → '{enhanced}' (slots: {slots})")

    return enhanced


def get_interest_keywords(interest: str, limit: int = 5) -> List[str]:
    """
    Get keywords for a specific interest.

    Args:
        interest: Interest name (French)
        limit: Maximum keywords to return

    Returns:
        List of keywords
    """
    interest_lower = interest.lower()
    if interest_lower in INTEREST_KEYWORDS:
        return INTEREST_KEYWORDS[interest_lower][:limit]
    return []


def get_occasion_keywords(occasion: str, limit: int = 5) -> List[str]:
    """
    Get keywords for a specific occasion.

    Args:
        occasion: Occasion name (French)
        limit: Maximum keywords to return

    Returns:
        List of keywords
    """
    if occasion in OCCASION_KEYWORDS:
        return OCCASION_KEYWORDS[occasion][:limit]
    return []


def get_relation_keywords(relation: str, limit: int = 3) -> List[str]:
    """
    Get keywords for a specific relation.

    Args:
        relation: Relation name (French)
        limit: Maximum keywords to return

    Returns:
        List of keywords
    """
    if relation in RELATION_KEYWORDS:
        return RELATION_KEYWORDS[relation][:limit]
    return []


def get_constraint_keywords(constraint: str, limit: int = 5) -> List[str]:
    """
    Get keywords for a specific constraint.

    Args:
        constraint: Constraint name
        limit: Maximum keywords to return

    Returns:
        List of keywords
    """
    constraint_lower = constraint.lower()
    if constraint_lower in CONSTRAINT_KEYWORDS:
        return CONSTRAINT_KEYWORDS[constraint_lower][:limit]
    return []


def build_search_keywords(
    slots: SlotResponse,
    base_query: Optional[str] = None,
    max_keywords: int = 10,
) -> List[str]:
    """
    Build search keywords from slots.

    Args:
        slots: Extracted slots
        base_query: Optional base query to include
        max_keywords: Maximum keywords to return

    Returns:
        List of search keywords (deduplicated, prioritized)
    """
    keywords: List[str] = []
    seen: Set[str] = set()

    # Helper to add keywords without duplicates
    def add_keywords(new_keywords: List[str]):
        for kw in new_keywords:
            kw_lower = kw.lower()
            if kw_lower not in seen:
                seen.add(kw_lower)
                keywords.append(kw)

    # Priority 1: Base query words (if provided)
    if base_query:
        query_words = base_query.lower().split()
        stopwords = {"le", "la", "les", "un", "une", "des", "pour", "avec", "de", "du", "et", "ou"}
        filtered = [w for w in query_words if len(w) >= 3 and w not in stopwords]
        add_keywords(filtered[:3])

    # Priority 2: Interests (most important for product matching)
    if slots.interests:
        for interest in slots.interests[:3]:
            interest_kws = get_interest_keywords(interest, limit=2)
            add_keywords(interest_kws)

    # Priority 3: Occasion
    if slots.occasion and slots.occasion != "none":
        occasion_kws = get_occasion_keywords(slots.occasion, limit=2)
        add_keywords(occasion_kws)

    # Priority 4: Relation
    if slots.relation and slots.relation != "autre":
        relation_kws = get_relation_keywords(slots.relation, limit=1)
        add_keywords(relation_kws)

    # Priority 5: Age persona
    if slots.age:
        age_kws = get_age_persona_keywords(slots.age)
        add_keywords(age_kws[:1])

    # Priority 6: Constraints
    if slots.constraints:
        for constraint in slots.constraints[:2]:
            constraint_kws = get_constraint_keywords(constraint, limit=1)
            add_keywords(constraint_kws)

    # Limit total keywords
    return keywords[:max_keywords]


def format_search_query(keywords: List[str]) -> str:
    """
    Format keywords into search query string.

    Args:
        keywords: List of keywords

    Returns:
        Formatted search query
    """
    return " ".join(keywords)


__all__ = [
    "enhance_query_with_ontology",
    "get_interest_keywords",
    "get_occasion_keywords",
    "get_relation_keywords",
    "get_constraint_keywords",
    "get_age_persona_keywords",
    "build_search_keywords",
    "format_search_query",
    "INTEREST_KEYWORDS",
    "OCCASION_KEYWORDS",
    "RELATION_KEYWORDS",
    "CONSTRAINT_KEYWORDS",
]
