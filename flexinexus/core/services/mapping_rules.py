"""
Deterministic Mapping Rules Engine - V2.

This module provides functions to calculate a deterministic score for a
field-to-concept mapping based on a set of heuristics, including:
- Name similarity (Jaccard)
- Synonym matching
- Sample value analysis (data type and pattern matching)
"""
import re
from typing import Any, List, Optional, Set

# A simple, hardcoded dictionary of synonyms for common concepts.
# In a production system, this would be part of the ontology definition.
SYNONYM_GROUPS = [
    {"price", "amount", "cost", "value"},
    {"identifier", "id", "key"},
    {"name", "title", "label"},
    {"description", "desc", "details"},
]

def _get_synonyms(word: str) -> Set[str]:
    """Finds a set of synonyms for a given word."""
    word_lower = word.lower()
    for group in SYNONYM_GROUPS:
        if word_lower in group:
            return group
    return {word_lower}

def _calculate_name_similarity(field_name: str, concept_name: str) -> float:
    """Calculates name similarity using Jaccard index on token sets, expanded with synonyms."""
    field_tokens = set(field_name.lower().replace("_", " ").split())
    concept_tokens = set(concept_name.lower().replace(".", " ").split())

    expanded_field_tokens: Set[str] = set()
    for token in field_tokens:
        expanded_field_tokens.update(_get_synonyms(token))

    expanded_concept_tokens: Set[str] = set()
    for token in concept_tokens:
        expanded_concept_tokens.update(_get_synonyms(token))

    intersection = len(expanded_field_tokens.intersection(expanded_concept_tokens))
    union = len(expanded_field_tokens.union(expanded_concept_tokens))

    return intersection / union if union > 0 else 0.0

def _analyze_sample_values(concept_name: str, sample_values: List[Any]) -> float:
    """Analyzes sample values to see if they match the expected pattern for a concept."""
    if not sample_values:
        return 0.5  # Neutral score if no samples

    concept_lower = concept_name.lower()
    scores = []

    if "price" in concept_lower or "amount" in concept_lower:
        # Expect numeric values
        for value in sample_values:
            is_numeric = isinstance(value, (int, float)) or (isinstance(value, str) and re.match(r'^-?\d+(\.\d+)?$', value))
            scores.append(1.0 if is_numeric else 0.0)

    elif "id" in concept_lower or "identifier" in concept_lower:
        # Expect strings or integers, often non-zero
        for value in sample_values:
            scores.append(1.0 if value else 0.0)

    elif "name" in concept_lower or "title" in concept_lower:
        # Expect non-empty strings
        for value in sample_values:
            scores.append(1.0 if isinstance(value, str) and value else 0.0)

    else:
        return 0.5 # Neutral score for unhandled concepts

    return sum(scores) / len(scores) if scores else 0.5

def get_deterministic_score(
    field_name: str, concept_name: str, sample_values: Optional[List[Any]] = None
) -> float:
    """
    Calculate an enhanced deterministic score by combining name similarity and sample value analysis.
    """
    # Weights for each component of the score
    NAME_SIMILARITY_WEIGHT = 0.6
    SAMPLE_ANALYSIS_WEIGHT = 0.4

    # 1. Calculate name similarity score (now with synonyms)
    name_score = _calculate_name_similarity(field_name, concept_name)

    # 2. Analyze sample values
    sample_score = _analyze_sample_values(concept_name, sample_values or [])

    # 3. Combine scores with weighting
    final_score = (name_score * NAME_SIMILARITY_WEIGHT) + (sample_score * SAMPLE_ANALYSIS_WEIGHT)

    return final_score

