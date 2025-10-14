"""
Knowledge Base Query Engine - Recherche et matching de patterns.

Implémente des stratégies de recherche sophistiquées pour trouver
les patterns les plus pertinents selon le contexte.
"""

import logging
import re
from typing import Any, Dict, List, Optional, Tuple

from .base import (
    KnowledgeBase,
    KnowledgeEntry,
    PatternType,
    SemanticPattern,
    SourceType,
)
from flexinexus.core.types import DomainType

logger = logging.getLogger(__name__)


class PatternMatcher:
    """
    Moteur de matching de patterns avec stratégies multiples.
    
    Implémente une hiérarchie de matching :
    1. Exact match (100% confidence)
    2. Regex match (90% confidence)
    3. Fuzzy match (70-90% confidence)
    4. Semantic match (60-80% confidence)
    """
    
    def __init__(self):
        self.exact_weight = 1.0
        self.regex_weight = 0.9
        self.fuzzy_weight = 0.8
        self.semantic_weight = 0.7
    
    def match_exact(self, candidate: str, pattern: str) -> Tuple[bool, float]:
        """Match exact (case-insensitive)."""
        if candidate.lower() == pattern.lower():
            return True, self.exact_weight
        return False, 0.0
    
    def match_regex(self, candidate: str, pattern: str) -> Tuple[bool, float]:
        """Match regex si le pattern est une expression régulière."""
        try:
            # Détecter si c'est un pattern regex
            if any(char in pattern for char in r".*+?[]{}()|^\$"):
                if re.match(pattern, candidate, re.IGNORECASE):
                    return True, self.regex_weight
        except re.error:
            pass
        
        return False, 0.0
    
    def match_fuzzy(self, candidate: str, pattern: str) -> Tuple[bool, float]:
        """
        Match fuzzy basé sur :
        - Substring matching
        - Common tokens
        - Edit distance (simple)
        """
        candidate_lower = candidate.lower()
        pattern_lower = pattern.lower()
        
        # Substring match
        if pattern_lower in candidate_lower or candidate_lower in pattern_lower:
            # Calculer ratio de longueur
            max_len = max(len(candidate_lower), len(pattern_lower))
            min_len = min(len(candidate_lower), len(pattern_lower))
            ratio = min_len / max_len
            return True, self.fuzzy_weight * ratio
        
        # Token matching
        candidate_tokens = set(candidate_lower.split('_'))
        pattern_tokens = set(pattern_lower.split('_'))
        
        if candidate_tokens & pattern_tokens:
            # Jaccard similarity
            intersection = len(candidate_tokens & pattern_tokens)
            union = len(candidate_tokens | pattern_tokens)
            similarity = intersection / union
            
            if similarity >= 0.5:
                return True, self.fuzzy_weight * similarity
        
        return False, 0.0
    
    def match_semantic(
        self,
        candidate: str,
        pattern: str,
        context: Optional[Dict[str, Any]] = None
    ) -> Tuple[bool, float]:
        """
        Match sémantique basé sur :
        - Synonymes communs
        - Context similarity
        - Domain knowledge
        """
        # Liste de synonymes sémantiques courants
        semantic_mappings = {
            # Identifiants
            'id': {'identifier', 'key', 'uid', 'uuid', 'ref', 'reference'},
            'title': {'name', 'label', 'heading', 'description'},
            'description': {'desc', 'summary', 'detail', 'details', 'info'},
            
            # Prix
            'price': {'cost', 'amount', 'value', 'rate', 'fee'},
            'currency': {'curr', 'money_type', 'symbol'},
            
            # Images
            'image': {'img', 'picture', 'photo', 'thumbnail', 'pic'},
            'url': {'link', 'href', 'uri', 'address'},
            
            # Quantités
            'quantity': {'qty', 'count', 'amount', 'stock', 'available'},
            'rating': {'score', 'stars', 'review_score'},
        }
        
        candidate_lower = candidate.lower()
        pattern_lower = pattern.lower()
        
        # Chercher correspondance sémantique
        for key, synonyms in semantic_mappings.items():
            if key in pattern_lower or any(syn in pattern_lower for syn in synonyms):
                if key in candidate_lower or any(syn in candidate_lower for syn in synonyms):
                    return True, self.semantic_weight
        
        return False, 0.0
    
    def match(
        self,
        candidate: str,
        pattern: SemanticPattern,
        context: Optional[Dict[str, Any]] = None
    ) -> Tuple[bool, float]:
        """
        Match un candidat contre un pattern avec toutes les stratégies.
        
        Retourne (matched, confidence)
        """
        pattern_str = pattern.source_pattern
        
        # 1. Try exact match
        matched, confidence = self.match_exact(candidate, pattern_str)
        if matched:
            return True, confidence
        
        # 2. Try regex match
        matched, confidence = self.match_regex(candidate, pattern_str)
        if matched:
            return True, confidence
        
        # 3. Try fuzzy match
        matched, confidence = self.match_fuzzy(candidate, pattern_str)
        if matched:
            return True, confidence
        
        # 4. Try semantic match
        matched, confidence = self.match_semantic(candidate, pattern_str, context)
        if matched:
            return True, confidence
        
        return False, 0.0


class KnowledgeQuery:
    """
    Query engine pour la Knowledge Base.
    
    Permet des recherches sophistiquées avec :
    - Filtrage multi-critères
    - Ranking par pertinence
    - Consensus multi-sources
    """
    
    def __init__(self, kb: KnowledgeBase):
        self.kb = kb
        self.matcher = PatternMatcher()
    
    def find_field_mapping(
        self,
        field_name: str,
        domain: DomainType,
        context: Optional[Dict[str, Any]] = None,
        min_confidence: float = 0.7,
    ) -> List[Tuple[KnowledgeEntry, float]]:
        """
        Trouve les mappings de champs les plus pertinents.
        
        Args:
            field_name: Nom du champ à mapper
            domain: Domaine cible
            context: Context additionnel
            min_confidence: Confiance minimale requise
        
        Returns:
            Liste de (KnowledgeEntry, match_confidence) triée par pertinence
        """
        # Récupérer entrées candidates
        candidates = self.kb.find_patterns(
            domain=domain,
            pattern_type=PatternType.FIELD_MAPPING,
            min_confidence=0.0,  # On filtre après matching
        )
        
        results = []
        for entry in candidates:
            # Match le field_name contre le pattern
            matched, match_confidence = self.matcher.match(
                field_name,
                entry.pattern,
                context
            )
            
            if matched:
                # Calculer confiance finale
                final_confidence = (
                    match_confidence * 0.6 +
                    entry.confidence.weighted_confidence * 0.4
                )
                
                if final_confidence >= min_confidence:
                    results.append((entry, final_confidence))
        
        # Tri par confiance décroissante
        results.sort(key=lambda x: x[1], reverse=True)
        
        logger.debug(
            f"Found {len(results)} field mappings for '{field_name}' "
            f"in domain {domain.value}"
        )
        
        return results
    
    def find_best_mapping(
        self,
        field_name: str,
        domain: DomainType,
        context: Optional[Dict[str, Any]] = None,
        min_confidence: float = 0.85,
    ) -> Optional[str]:
        """
        Trouve le meilleur mapping pour un champ.
        
        Returns:
            Le target_pattern du meilleur mapping, ou None si aucun trouvé
        """
        mappings = self.find_field_mapping(
            field_name, domain, context, min_confidence
        )
        
        if not mappings:
            return None
        
        best_entry, best_confidence = mappings[0]
        logger.info(
            f"Best mapping for '{field_name}': "
            f"'{best_entry.pattern.target_pattern}' "
            f"(confidence: {best_confidence:.2f})"
        )
        
        return best_entry.pattern.target_pattern
    
    def get_consensus_mapping(
        self,
        field_name: str,
        domain: DomainType,
        context: Optional[Dict[str, Any]] = None,
        min_confidence: float = 0.7,
        consensus_threshold: int = 2,
    ) -> Optional[Tuple[str, float]]:
        """
        Obtient un mapping par consensus multi-sources.
        
        Requiert que plusieurs sources indépendantes s'accordent
        sur le même mapping pour augmenter la confiance.
        
        Args:
            field_name: Champ à mapper
            domain: Domaine
            context: Context
            min_confidence: Confiance minimale par source
            consensus_threshold: Nombre minimum de sources d'accord
        
        Returns:
            (target_pattern, consensus_confidence) ou None
        """
        mappings = self.find_field_mapping(
            field_name, domain, context, min_confidence
        )
        
        if len(mappings) < consensus_threshold:
            return None
        
        # Grouper par target_pattern
        target_votes: Dict[str, List[Tuple[KnowledgeEntry, float]]] = {}
        
        for entry, confidence in mappings:
            target = entry.pattern.target_pattern
            if target not in target_votes:
                target_votes[target] = []
            target_votes[target].append((entry, confidence))
        
        # Trouver le target avec le plus de votes de haute confiance
        best_target = None
        best_consensus_confidence = 0.0
        
        for target, votes in target_votes.items():
            if len(votes) >= consensus_threshold:
                # Calculer confiance de consensus
                avg_confidence = sum(conf for _, conf in votes) / len(votes)
                
                # Bonus pour diversité des sources
                source_diversity = len(set(entry.source for entry, _ in votes))
                diversity_bonus = min(source_diversity * 0.1, 0.3)
                
                consensus_confidence = min(avg_confidence + diversity_bonus, 1.0)
                
                if consensus_confidence > best_consensus_confidence:
                    best_target = target
                    best_consensus_confidence = consensus_confidence
        
        if best_target:
            logger.info(
                f"Consensus mapping for '{field_name}': "
                f"'{best_target}' "
                f"(confidence: {best_consensus_confidence:.2f}, "
                f"votes: {len(target_votes[best_target])})"
            )
            return best_target, best_consensus_confidence
        
        return None
    
    def get_domain_patterns(
        self,
        domain: DomainType,
        pattern_type: Optional[PatternType] = None,
    ) -> List[KnowledgeEntry]:
        """Récupère tous les patterns pour un domaine."""
        return self.kb.find_patterns(
            domain=domain,
            pattern_type=pattern_type,
            min_confidence=0.0,
        )
    
    def get_high_confidence_patterns(
        self,
        domain: DomainType,
        min_confidence: float = 0.9,
    ) -> List[KnowledgeEntry]:
        """Récupère les patterns de très haute confiance."""
        return self.kb.find_patterns(
            domain=domain,
            min_confidence=min_confidence,
        )

