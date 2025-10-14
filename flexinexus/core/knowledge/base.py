"""
Knowledge Base - Modèles de données fondamentaux.

Implémente les structures de base pour la Knowledge Base évolutive.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Set
from uuid import uuid4

from flexinexus.core.types import DomainType


class SourceType(str, Enum):
    """Type de source pour un pattern de connaissance."""
    
    EMPIRICAL = "empirical"  # Appris depuis données réelles
    DOCUMENTATION = "documentation"  # Extrait de documentation API
    USER_FEEDBACK = "user_feedback"  # Corrigé par utilisateur
    LLM_GENERATED = "llm_generated"  # Généré par LLM
    DETERMINISTIC = "deterministic"  # Règle déterministe (regex, exact)
    HEURISTIC = "heuristic"  # Heuristique (similarité, contexte)


class PatternType(str, Enum):
    """Type de pattern sémantique."""
    
    FIELD_MAPPING = "field_mapping"  # Mapping nom de champ
    VALUE_PATTERN = "value_pattern"  # Pattern de valeur
    RELATIONSHIP = "relationship"  # Relation entre entités
    CONSTRAINT = "constraint"  # Contrainte de validation
    TRANSFORMATION = "transformation"  # Transformation de données


@dataclass
class PatternConfidence:
    """Scoring de confiance pour un pattern."""
    
    confidence: float  # 0.0 - 1.0
    source_weight: float  # Poids selon source
    success_rate: float  # Taux de succès historique
    sample_size: int  # Nombre d'observations
    last_validated: datetime
    
    @property
    def is_reliable(self) -> bool:
        """Pattern est-il suffisamment fiable ?"""
        return (
            self.confidence >= 0.85 and
            self.success_rate >= 0.90 and
            self.sample_size >= 3
        )
    
    @property
    def weighted_confidence(self) -> float:
        """Confiance pondérée finale."""
        return min(
            self.confidence * self.source_weight * self.success_rate,
            1.0
        )


@dataclass
class SemanticPattern:
    """Pattern sémantique avec contexte et métadonnées."""
    
    id: str = field(default_factory=lambda: str(uuid4()))
    pattern_type: PatternType = PatternType.FIELD_MAPPING
    domain: DomainType = DomainType.UNKNOWN
    
    # Contenu du pattern
    source_pattern: str = ""  # Pattern source (ex: "product_name", "price_usd")
    target_pattern: str = ""  # Pattern cible (ex: "title", "price")
    
    # Contexte
    context: Dict[str, Any] = field(default_factory=dict)
    examples: List[Dict[str, Any]] = field(default_factory=list)
    
    # Métadonnées
    description: str = ""
    tags: Set[str] = field(default_factory=set)
    
    # Validation
    validation_rules: List[str] = field(default_factory=list)
    
    def matches(self, candidate: str, context: Optional[Dict] = None) -> bool:
        """Vérifie si un candidat matche ce pattern."""
        # Exact match
        if candidate.lower() == self.source_pattern.lower():
            return True
        
        # Context match si fourni
        if context and self.context:
            for key, value in self.context.items():
                if context.get(key) == value:
                    return True
        
        return False
    
    def similarity(self, other: "SemanticPattern") -> float:
        """Calcule similarité avec un autre pattern."""
        score = 0.0
        
        # Similarité textuelle
        if self.source_pattern.lower() in other.source_pattern.lower() or \
           other.source_pattern.lower() in self.source_pattern.lower():
            score += 0.4
        
        # Même domaine
        if self.domain == other.domain:
            score += 0.3
        
        # Même type
        if self.pattern_type == other.pattern_type:
            score += 0.2
        
        # Tags communs
        common_tags = self.tags & other.tags
        if common_tags:
            score += 0.1 * (len(common_tags) / max(len(self.tags), len(other.tags), 1))
        
        return min(score, 1.0)


@dataclass
class KnowledgeEntry:
    """Entrée dans la Knowledge Base avec tracking complet."""
    
    id: str = field(default_factory=lambda: str(uuid4()))
    pattern: SemanticPattern = field(default_factory=SemanticPattern)
    confidence: PatternConfidence = field(
        default_factory=lambda: PatternConfidence(
            confidence=0.5,
            source_weight=1.0,
            success_rate=0.0,
            sample_size=0,
            last_validated=datetime.now()
        )
    )
    
    # Source et traçabilité
    source: SourceType = SourceType.EMPIRICAL
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    # Statistiques d'usage
    success_count: int = 0
    failure_count: int = 0
    total_uses: int = 0
    
    # Metadata
    origin: str = ""  # API/DB/File d'origine
    version: str = "1.0.0"
    
    @property
    def success_rate(self) -> float:
        """Taux de succès calculé."""
        if self.total_uses == 0:
            return 0.0
        return self.success_count / self.total_uses
    
    def record_success(self):
        """Enregistre une utilisation réussie."""
        self.success_count += 1
        self.total_uses += 1
        self.updated_at = datetime.now()
        
        # Boost confidence légèrement
        self.confidence.confidence = min(
            self.confidence.confidence + 0.02,
            1.0
        )
        self.confidence.success_rate = self.success_rate
        self.confidence.sample_size = self.total_uses
    
    def record_failure(self):
        """Enregistre un échec."""
        self.failure_count += 1
        self.total_uses += 1
        self.updated_at = datetime.now()
        
        # Réduit confidence
        self.confidence.confidence = max(
            self.confidence.confidence - 0.05,
            0.0
        )
        self.confidence.success_rate = self.success_rate
        self.confidence.sample_size = self.total_uses
    
    def to_dict(self) -> Dict[str, Any]:
        """Sérialisation en dict."""
        return {
            "id": self.id,
            "pattern": {
                "id": self.pattern.id,
                "type": self.pattern.pattern_type.value,
                "domain": self.pattern.domain.value,
                "source_pattern": self.pattern.source_pattern,
                "target_pattern": self.pattern.target_pattern,
                "context": self.pattern.context,
                "examples": self.pattern.examples,
                "description": self.pattern.description,
                "tags": list(self.pattern.tags),
                "validation_rules": self.pattern.validation_rules,
            },
            "confidence": {
                "confidence": self.confidence.confidence,
                "source_weight": self.confidence.source_weight,
                "success_rate": self.confidence.success_rate,
                "sample_size": self.confidence.sample_size,
                "last_validated": self.confidence.last_validated.isoformat(),
                "weighted_confidence": self.confidence.weighted_confidence,
            },
            "source": self.source.value,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "success_count": self.success_count,
            "failure_count": self.failure_count,
            "total_uses": self.total_uses,
            "origin": self.origin,
            "version": self.version,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "KnowledgeEntry":
        """Désérialisation depuis dict."""
        pattern_data = data.get("pattern", {})
        confidence_data = data.get("confidence", {})
        
        pattern = SemanticPattern(
            id=pattern_data.get("id", str(uuid4())),
            pattern_type=PatternType(pattern_data.get("type", "field_mapping")),
            domain=DomainType(pattern_data.get("domain", "unknown")),
            source_pattern=pattern_data.get("source_pattern", ""),
            target_pattern=pattern_data.get("target_pattern", ""),
            context=pattern_data.get("context", {}),
            examples=pattern_data.get("examples", []),
            description=pattern_data.get("description", ""),
            tags=set(pattern_data.get("tags", [])),
            validation_rules=pattern_data.get("validation_rules", []),
        )
        
        confidence = PatternConfidence(
            confidence=confidence_data.get("confidence", 0.5),
            source_weight=confidence_data.get("source_weight", 1.0),
            success_rate=confidence_data.get("success_rate", 0.0),
            sample_size=confidence_data.get("sample_size", 0),
            last_validated=datetime.fromisoformat(
                confidence_data.get("last_validated", datetime.now().isoformat())
            ),
        )
        
        return cls(
            id=data.get("id", str(uuid4())),
            pattern=pattern,
            confidence=confidence,
            source=SourceType(data.get("source", "empirical")),
            created_at=datetime.fromisoformat(
                data.get("created_at", datetime.now().isoformat())
            ),
            updated_at=datetime.fromisoformat(
                data.get("updated_at", datetime.now().isoformat())
            ),
            success_count=data.get("success_count", 0),
            failure_count=data.get("failure_count", 0),
            total_uses=data.get("total_uses", 0),
            origin=data.get("origin", ""),
            version=data.get("version", "1.0.0"),
        )


class KnowledgeBase:
    """
    Knowledge Base principale - système d'intelligence évolutive.
    
    Gère une collection de KnowledgeEntry avec capacités de :
    - Query et recherche de patterns
    - Apprentissage automatique
    - Consensus multi-sources
    - Persistance et versioning
    """
    
    def __init__(self):
        self.entries: Dict[str, KnowledgeEntry] = {}
        self._domain_index: Dict[DomainType, Set[str]] = {}
        self._pattern_index: Dict[PatternType, Set[str]] = {}
        self._source_index: Dict[SourceType, Set[str]] = {}
    
    def add_entry(self, entry: KnowledgeEntry):
        """Ajoute une entrée à la KB."""
        self.entries[entry.id] = entry
        
        # Index par domain
        if entry.pattern.domain not in self._domain_index:
            self._domain_index[entry.pattern.domain] = set()
        self._domain_index[entry.pattern.domain].add(entry.id)
        
        # Index par pattern type
        if entry.pattern.pattern_type not in self._pattern_index:
            self._pattern_index[entry.pattern.pattern_type] = set()
        self._pattern_index[entry.pattern.pattern_type].add(entry.id)
        
        # Index par source
        if entry.source not in self._source_index:
            self._source_index[entry.source] = set()
        self._source_index[entry.source].add(entry.id)
    
    def get_entry(self, entry_id: str) -> Optional[KnowledgeEntry]:
        """Récupère une entrée par ID."""
        return self.entries.get(entry_id)
    
    def find_patterns(
        self,
        domain: Optional[DomainType] = None,
        pattern_type: Optional[PatternType] = None,
        source: Optional[SourceType] = None,
        min_confidence: float = 0.0,
    ) -> List[KnowledgeEntry]:
        """Recherche de patterns avec filtres."""
        candidates = set(self.entries.keys())
        
        # Filtrage par domain
        if domain and domain in self._domain_index:
            candidates &= self._domain_index[domain]
        
        # Filtrage par pattern type
        if pattern_type and pattern_type in self._pattern_index:
            candidates &= self._pattern_index[pattern_type]
        
        # Filtrage par source
        if source and source in self._source_index:
            candidates &= self._source_index[source]
        
        # Récupération et filtrage par confidence
        results = []
        for entry_id in candidates:
            entry = self.entries[entry_id]
            if entry.confidence.weighted_confidence >= min_confidence:
                results.append(entry)
        
        # Tri par confiance décroissante
        results.sort(
            key=lambda e: e.confidence.weighted_confidence,
            reverse=True
        )
        
        return results
    
    def find_similar_patterns(
        self,
        pattern: SemanticPattern,
        min_similarity: float = 0.7,
        limit: int = 10,
    ) -> List[KnowledgeEntry]:
        """Trouve des patterns similaires."""
        results = []
        
        for entry in self.entries.values():
            similarity = pattern.similarity(entry.pattern)
            if similarity >= min_similarity:
                results.append((entry, similarity))
        
        # Tri par similarité décroissante
        results.sort(key=lambda x: x[1], reverse=True)
        
        return [entry for entry, _ in results[:limit]]
    
    def get_statistics(self) -> Dict[str, Any]:
        """Statistiques de la Knowledge Base."""
        total = len(self.entries)
        if total == 0:
            return {
                "total_entries": 0,
                "avg_confidence": 0.0,
                "avg_success_rate": 0.0,
                "domains": {},
                "sources": {},
            }
        
        total_confidence = sum(
            e.confidence.weighted_confidence for e in self.entries.values()
        )
        total_success_rate = sum(
            e.success_rate for e in self.entries.values() if e.total_uses > 0
        )
        entries_with_uses = sum(1 for e in self.entries.values() if e.total_uses > 0)
        
        return {
            "total_entries": total,
            "avg_confidence": total_confidence / total,
            "avg_success_rate": total_success_rate / max(entries_with_uses, 1),
            "domains": {
                domain.value: len(ids)
                for domain, ids in self._domain_index.items()
            },
            "sources": {
                source.value: len(ids)
                for source, ids in self._source_index.items()
            },
            "pattern_types": {
                ptype.value: len(ids)
                for ptype, ids in self._pattern_index.items()
            },
        }

