"""
Knowledge Base System - Core du système d'apprentissage et d'intelligence évolutive.

Ce module implémente un système de Knowledge Base qui :
- Stocke des patterns sémantiques avec leur confiance
- Apprend automatiquement des succès/échecs
- Fournit une hiérarchie de sources (empirique, doc, user, LLM)
- Permet le consensus multi-sources pour précision chirurgicale
"""

from .base import (
    KnowledgeBase,
    KnowledgeEntry,
    SemanticPattern,
    SourceType,
    PatternType,
    PatternConfidence,
)
from .storage import KnowledgeStorage, InMemoryStorage, PersistentStorage
from .query import KnowledgeQuery, PatternMatcher
from .evolution import KnowledgeLearner

__all__ = [
    "KnowledgeBase",
    "KnowledgeEntry",
    "SemanticPattern",
    "SourceType",
    "PatternType",
    "PatternConfidence",
    "KnowledgeStorage",
    "InMemoryStorage",
    "PersistentStorage",
    "KnowledgeQuery",
    "PatternMatcher",
    "KnowledgeLearner",
]

