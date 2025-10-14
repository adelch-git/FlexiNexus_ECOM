"""
Intelligence System - Système de décision multi-niveaux.

Architecture hiérarchique :
1. Deterministic Intelligence : Règles exactes (EXISTANT: detect_field_semantic)
2. Heuristic Intelligence : Similarité, contexte, inférence (IMPLÉMENTÉ)
3. LLM Intelligence : LLM avec guardrails stricts (À VENIR)
4. Consensus System : Vote multi-sources (IMPLÉMENTÉ dans integration.py)

ZÉRO DUPLICATION:
- Utilise detect_field_semantic existant
- Utilise PatternMatcher existant
- Ajoute ContextAnalyzer + FieldInference + RobustFieldMatcher
"""

from .heuristic import (
    ContextAnalyzer,
    ContextAnalysis,
    FieldInference,
    InferenceResult,
)
from .integration import (
    RobustFieldMatcher,
    FieldMatch,
    MatchSource,
)

__all__ = [
    "ContextAnalyzer",
    "ContextAnalysis",
    "FieldInference",
    "InferenceResult",
    "RobustFieldMatcher",
    "FieldMatch",
    "MatchSource",
]

