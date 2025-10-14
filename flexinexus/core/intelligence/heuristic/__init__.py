"""
Heuristic Intelligence - Inférence contextuelle et statistique.

Ce module implémente l'intelligence heuristique pour la détection de champs:
- Analyse de contexte depuis sample data
- Inférence statistique de types sémantiques
- Règles d'inférence basées sur domaine

NOTE: ZÉRO duplication - Utilise les composants existants:
- FIELD_PATTERNS de schema_to_onto.py
- FieldSemantic de schema_to_onto.py
- PatternMatcher de knowledge/query.py
"""

from .context_analyzer import ContextAnalyzer, ContextAnalysis
from .field_inference import FieldInference, InferenceResult

__all__ = [
    "ContextAnalyzer",
    "ContextAnalysis",
    "FieldInference",
    "InferenceResult",
]

