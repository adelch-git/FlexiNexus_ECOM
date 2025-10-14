"""
Robust Field Matcher - Intégration de tous les composants de détection.

Orchestrateur qui combine TOUS les systèmes existants et nouveaux:
- Détection déterministe (EXISTANT: detect_field_semantic)
- Pattern matching (EXISTANT: PatternMatcher)
- Context analysis (NOUVEAU: ContextAnalyzer)
- Field inference (NOUVEAU: FieldInference)
- Consensus system (NOUVEAU)

ZÉRO DUPLICATION - Pure intégration et orchestration.
"""

import logging
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

import re
from flexinexus.core.types import DomainType
from flexinexus.core.ontology.universal_core import (
    CoreSemantic,
    CORE_FIELD_PATTERNS,
)
from flexinexus.packs.ecommerce.ecommerce_pack import (
    ECommerceSemantic,
    ECOMMERCE_FIELD_PATTERNS,
)
from typing import Union

# Type alias for backward compatibility: accepts Core, Pack, or generic string
FieldSemantic = Union[CoreSemantic, ECommerceSemantic, str]

# Simple pattern-based field detection (backward compat with old detect_field_semantic)
def detect_field_semantic(field_name: str) -> FieldSemantic:
    """Detect semantic type from field name using patterns.
    
    Priority: E-commerce patterns first (more specific), then Core patterns (generic).
    """
    field_lower = field_name.lower()
    
    # 1. Try E-commerce patterns first (more specific)
    for semantic, patterns in ECOMMERCE_FIELD_PATTERNS.items():
        for pattern in patterns:
            if re.match(pattern, field_lower, re.IGNORECASE):
                return semantic
    
    # 2. Fallback to Core patterns (generic)
    for semantic, patterns in CORE_FIELD_PATTERNS.items():
        for pattern in patterns:
            if re.match(pattern, field_lower, re.IGNORECASE):
                return semantic
    
    return CoreSemantic.UNKNOWN  # Default
from flexinexus.core.knowledge.query import PatternMatcher
from flexinexus.core.knowledge.base import SemanticPattern, PatternType

from .heuristic.context_analyzer import ContextAnalyzer, ContextAnalysis
from .heuristic.field_inference import FieldInference, InferenceResult

logger = logging.getLogger(__name__)

# Import metrics (optional)
try:
    from flexinexus.core.metrics.prometheus import get_metrics_registry
    METRICS_AVAILABLE = True
except ImportError:
    METRICS_AVAILABLE = False
    logger.debug("Metrics not available for RobustFieldMatcher")


class MatchSource(str, Enum):
    """Source d'un match de champ."""
    DETERMINISTIC = "deterministic"  # detect_field_semantic
    PATTERN = "pattern"  # PatternMatcher
    CONTEXT = "context"  # ContextAnalyzer
    INFERENCE = "inference"  # FieldInference
    CONSENSUS = "consensus"  # Combinaison de plusieurs


@dataclass
class FieldMatch:
    """Résultat de matching d'un champ."""
    
    field_name: str
    semantic_type: FieldSemantic
    confidence: float
    source: MatchSource
    reasoning: List[str]
    
    # Détails par source
    deterministic_result: Optional[FieldSemantic] = None
    pattern_results: List[Tuple[str, float]] = None
    context_analysis: Optional[ContextAnalysis] = None
    inference_result: Optional[InferenceResult] = None
    
    def __repr__(self) -> str:
        return (
            f"FieldMatch({self.field_name} → {self.semantic_type.value}, "
            f"confidence={self.confidence:.2f}, source={self.source.value})"
        )


class RobustFieldMatcher:
    """
    Matcher robuste combinant TOUS les systèmes de détection.
    
    Architecture multi-niveaux:
    1. Détection déterministe (100% confidence) - EXISTANT
    2. Knowledge Base Query (85-95% confidence) - NOUVEAU ⭐
    3. Pattern matching (70-90% confidence) - EXISTANT
    4. Context analysis (60-85% confidence) - NOUVEAU
    5. Statistical inference (45-80% confidence) - NOUVEAU
    6. Consensus system - NOUVEAU
    
    ZÉRO duplication - Pure orchestration.
    """
    
    def __init__(self, kb: Optional['KnowledgeBase'] = None, kb_storage: Optional['KnowledgeStorage'] = None):
        """
        Initialize RobustFieldMatcher with optional Knowledge Base.
        
        Args:
            kb: Knowledge Base instance for learned patterns (optional)
            kb_storage: Storage for persisting learned patterns (optional)
        """
        # Composants EXISTANTS (réutilisés)
        self.pattern_matcher = PatternMatcher()
        
        # Composants NOUVEAUX
        self.context_analyzer = ContextAnalyzer()
        self.field_inference = FieldInference()
        
        # Knowledge Base (PHASE 4.3 Integration)
        self.kb = kb
        self.kb_storage = kb_storage
        self.kb_learner = None
        
        # Initialize KB learner if KB provided
        if self.kb is not None:
            from flexinexus.core.knowledge import KnowledgeLearner
            self.kb_learner = KnowledgeLearner(self.kb)
            logger.info("RobustFieldMatcher initialized with Knowledge Base")
        
        # Configuration
        self.min_confidence = 0.60  # Confiance minimale pour retourner un match
        self.consensus_weight_deterministic = 1.0
        self.consensus_weight_kb = 0.95  # KB has high priority (learned patterns)
        self.consensus_weight_pattern = 0.8
        self.consensus_weight_context = 0.7
        self.consensus_weight_inference = 0.9
    
    async def match(
        self,
        field_name: str,
        sample_values: Optional[List[Any]] = None,
        domain: DomainType = DomainType.UNKNOWN,
        field_type: Optional[str] = None,
        additional_context: Optional[Dict[str, Any]] = None
    ) -> Optional[FieldMatch]:
        """
        Match un champ en utilisant TOUS les systèmes disponibles.
        
        Args:
            field_name: Nom du champ
            sample_values: Valeurs d'échantillon (pour context/inference)
            domain: Domaine pour règles spécifiques
            field_type: Type déclaré du champ (string, number, etc.)
            additional_context: Contexte additionnel
        
        Returns:
            FieldMatch avec meilleur résultat ou None
        """
        reasoning = []
        
        # 1. DÉTECTION DÉTERMINISTE (prioritaire - 100% confidence)
        deterministic = detect_field_semantic(field_name)
        
        if deterministic != CoreSemantic.UNKNOWN:
            reasoning.append(f"Deterministic match: {deterministic.value}")
            return FieldMatch(
                field_name=field_name,
                semantic_type=deterministic,
                confidence=1.0,
                source=MatchSource.DETERMINISTIC,
                reasoning=reasoning,
                deterministic_result=deterministic
            )
        
        reasoning.append("No deterministic match found")
        
        # 2. KNOWLEDGE BASE QUERY (learned patterns - high confidence)
        kb_result = None
        if self.kb is not None:
            try:
                kb_result = await self._query_knowledge_base(
                    field_name,
                    domain,
                    additional_context
                )
                
                if kb_result:
                    reasoning.append(
                        f"KB match: {kb_result.semantic_type.value} "
                        f"(confidence: {kb_result.confidence:.2f}, "
                        f"source: {kb_result.source.value})"
                    )
                    
                    # If KB has high confidence, return directly
                    if kb_result.confidence >= 0.90:
                        return kb_result
                else:
                    reasoning.append("No KB match found")
            
            except Exception as e:
                logger.warning(f"KB query failed for '{field_name}': {e}")
                reasoning.append(f"KB query error: {str(e)}")
        
        # 3. Si on a des sample values, utiliser context analysis + inference
        context_analysis = None
        inference_result = None
        
        if sample_values:
            try:
                # Analyse contextuelle
                context_analysis = await self.context_analyzer.analyze(
                    field_name,
                    sample_values,
                    domain,
                    additional_context
                )
                
                reasoning.append(
                    f"Context analysis: {len(context_analysis.semantic_candidates)} candidates"
                )
                
                # Inférence statistique
                if context_analysis.semantic_candidates:
                    inference_result = self.field_inference.infer(
                        field_name,
                        context_analysis,
                        domain,
                        additional_context
                    )
                    
                    if inference_result:
                        reasoning.extend(inference_result.reasoning)
                        
                        # Si inference a haute confiance, retourner directement
                        if inference_result.confidence >= 0.85:
                            return FieldMatch(
                                field_name=field_name,
                                semantic_type=inference_result.semantic_type,
                                confidence=inference_result.confidence,
                                source=MatchSource.INFERENCE,
                                reasoning=reasoning,
                                context_analysis=context_analysis,
                                inference_result=inference_result
                            )
            
            except Exception as e:
                logger.warning(f"Context/inference analysis failed for '{field_name}': {e}")
                reasoning.append(f"Context analysis error: {str(e)}")
        
        # 3. PATTERN MATCHING (fallback)
        pattern_results = []
        try:
            # Tester patterns existants
            for semantic, patterns in FIELD_PATTERNS.items():
                for pattern in patterns:
                    # Créer un SemanticPattern temporaire
                    semantic_pattern = SemanticPattern(
                        pattern_type=PatternType.FIELD_MAPPING,
                        domain=domain,
                        source_pattern=pattern,
                        target_pattern=semantic.value
                    )
                    
                    matched, confidence = self.pattern_matcher.match(
                        field_name,
                        semantic_pattern,
                        additional_context
                    )
                    
                    if matched:
                        pattern_results.append((semantic.value, confidence))
            
            if pattern_results:
                # Prendre le meilleur pattern match
                best_pattern = max(pattern_results, key=lambda x: x[1])
                reasoning.append(
                    f"Pattern match: {best_pattern[0]} "
                    f"(confidence: {best_pattern[1]:.2f})"
                )
        
        except Exception as e:
            logger.warning(f"Pattern matching failed for '{field_name}': {e}")
            reasoning.append(f"Pattern matching error: {str(e)}")
        
        # 4. Update comment for pattern matching
        # (Pattern matching section already numbered as 3)
        
        # 5. CONSENSUS SYSTEM
        candidates = {}
        
        # Ajouter KB result si disponible
        if kb_result:
            semantic = kb_result.semantic_type
            confidence = kb_result.confidence * self.consensus_weight_kb
            candidates[semantic] = candidates.get(semantic, 0.0) + confidence
            reasoning.append(
                f"KB vote: {semantic.value} ({confidence:.2f})"
            )
        
        # Ajouter inference result si disponible
        if inference_result:
            semantic = inference_result.semantic_type
            confidence = inference_result.confidence * self.consensus_weight_inference
            candidates[semantic] = candidates.get(semantic, 0.0) + confidence
            reasoning.append(
                f"Inference vote: {semantic.value} ({confidence:.2f})"
            )
        
        # Ajouter context analysis candidates
        if context_analysis and context_analysis.semantic_candidates:
            for semantic, conf in context_analysis.semantic_candidates.items():
                weighted_conf = conf * self.consensus_weight_context
                candidates[semantic] = candidates.get(semantic, 0.0) + weighted_conf
                reasoning.append(
                    f"Context vote: {semantic.value} ({weighted_conf:.2f})"
                )
        
        # Ajouter pattern results
        for semantic_str, conf in pattern_results:
            try:
                semantic = FieldSemantic(semantic_str)
                weighted_conf = conf * self.consensus_weight_pattern
                candidates[semantic] = candidates.get(semantic, 0.0) + weighted_conf
                reasoning.append(
                    f"Pattern vote: {semantic.value} ({weighted_conf:.2f})"
                )
            except ValueError:
                continue
        
        # Pas de candidats? Retourner None
        if not candidates:
            reasoning.append("No candidates from any source")
            logger.debug(f"No match found for field '{field_name}'")
            return None
        
        # Sélectionner le meilleur candidat
        best_semantic = max(candidates.items(), key=lambda x: x[1])
        best_semantic_type, best_score = best_semantic
        
        # Normaliser le score (il peut être > 1.0 après cumul)
        final_confidence = min(1.0, best_score)
        
        # Vérifier seuil minimal
        if final_confidence < self.min_confidence:
            reasoning.append(
                f"Best candidate {best_semantic_type.value} below threshold "
                f"({final_confidence:.2f} < {self.min_confidence})"
            )
            logger.debug(f"Confidence too low for field '{field_name}'")
            return None
        
        reasoning.append(
            f"Consensus winner: {best_semantic_type.value} "
            f"(confidence: {final_confidence:.2f})"
        )
        
        # Create final result
        final_result = FieldMatch(
            field_name=field_name,
            semantic_type=best_semantic_type,
            confidence=final_confidence,
            source=MatchSource.CONSENSUS,
            reasoning=reasoning,
            deterministic_result=deterministic if deterministic != CoreSemantic.UNKNOWN else None,
            pattern_results=pattern_results,
            context_analysis=context_analysis,
            inference_result=inference_result
        )
        
        # PHASE 4.3: Record successful match to KB for learning
        # Only record non-deterministic matches (deterministic are already known)
        if (self.kb is not None and self.kb_learner is not None and 
            final_confidence >= 0.80 and 
            final_result.source != MatchSource.DETERMINISTIC):
            try:
                await self._record_match_to_kb(
                    field_name,
                    final_result.semantic_type,
                    domain,
                    final_confidence
                )
            except Exception as e:
                logger.warning(f"Failed to record match to KB for '{field_name}': {e}")
        
        return final_result
    
    async def _query_knowledge_base(
        self,
        field_name: str,
        domain: DomainType,
        additional_context: Optional[Dict[str, Any]]
    ) -> Optional[FieldMatch]:
        """
        Query Knowledge Base for learned field patterns.
        
        Args:
            field_name: Field name to search for
            domain: Domain context
            additional_context: Additional context
        
        Returns:
            FieldMatch if found, None otherwise
        """
        from flexinexus.core.knowledge import KnowledgeQuery, PatternType
        
        metrics = get_metrics_registry() if METRICS_AVAILABLE else None
        
        # Create query engine
        kb_query = KnowledgeQuery(self.kb)
        
        # Search for field mapping patterns (with timing)
        if metrics:
            with metrics.kb_query_timer("hit" if True else "miss"):  # Will be updated below
                mappings = kb_query.find_field_mapping(
                    field_name,
                    domain,
                    min_confidence=0.70  # Lower threshold for KB query
                )
        else:
            mappings = kb_query.find_field_mapping(
                field_name,
                domain,
                min_confidence=0.70
            )
        
        if not mappings:
            if metrics:
                metrics.record_kb_query("miss")
            return None
        
        if metrics:
            metrics.record_kb_query("hit")
        
        # Get best mapping
        best_entry, match_confidence, match_type = mappings[0]
        
        # Map target pattern to FieldSemantic
        try:
            target_pattern = best_entry.pattern.target_pattern
            
            # Try to match target_pattern to FieldSemantic
            semantic_type = None
            for fs in FieldSemantic:
                if fs.value.lower() == target_pattern.lower():
                    semantic_type = fs
                    break
            
            if semantic_type is None:
                logger.warning(
                    f"KB returned unknown semantic type: {target_pattern}"
                )
                return None
            
            # Calculate final confidence (KB confidence * match confidence * source weight)
            final_confidence = (
                best_entry.confidence.weighted_confidence * 
                match_confidence * 
                self.consensus_weight_kb
            )
            
            # Record confidence score
            if metrics:
                metrics.record_kb_confidence(final_confidence)
            
            return FieldMatch(
                field_name=field_name,
                semantic_type=semantic_type,
                confidence=final_confidence,
                source=MatchSource.CONSENSUS,  # KB is a form of consensus
                reasoning=[
                    f"KB learned pattern: {best_entry.pattern.source_pattern} → {target_pattern}",
                    f"Pattern confidence: {best_entry.confidence.weighted_confidence:.3f}",
                    f"Match confidence: {match_confidence:.3f}",
                    f"Success rate: {best_entry.success_rate:.2%}",
                    f"Total uses: {best_entry.total_uses}"
                ]
            )
        
        except Exception as e:
            logger.error(f"Error processing KB result: {e}")
            if metrics:
                metrics.record_kb_error("query")
            return None
    
    async def _record_match_to_kb(
        self,
        field_name: str,
        semantic_type: FieldSemantic,
        domain: DomainType,
        confidence: float
    ):
        """
        Record a successful match to Knowledge Base for learning.
        
        Args:
            field_name: Source field name
            semantic_type: Matched semantic type
            domain: Domain context
            confidence: Match confidence
        """
        metrics = get_metrics_registry() if METRICS_AVAILABLE else None
        
        # Create field mapping dict
        field_mappings = {
            field_name: semantic_type.value
        }
        
        try:
            # Learn from this successful match
            self.kb_learner.learn_from_empirical_data(
                field_mappings,
                domain,
                "robust_field_matcher"
            )
            
            # Record learning event
            if metrics:
                metrics.record_kb_learning_event("pattern_learned")
            
            # Persist if storage available
            if self.kb_storage is not None:
                try:
                    await self.kb_storage.save(self.kb)
                    logger.debug(f"Persisted KB after learning field '{field_name}'")
                except Exception as e:
                    logger.warning(f"Failed to persist KB: {e}")
                    if metrics:
                        metrics.record_kb_error("save")
        
        except Exception as e:
            logger.error(f"Failed to record match to KB: {e}")
            if metrics:
                metrics.record_kb_error("learn")
    
    async def match_multiple(
        self,
        fields: Dict[str, Dict[str, Any]],
        domain: DomainType = DomainType.UNKNOWN,
        additional_context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Optional[FieldMatch]]:
        """
        Match plusieurs champs en batch.
        
        Args:
            fields: Dict de {field_name: {sample_values, type, ...}}
            domain: Domaine pour règles
            additional_context: Contexte additionnel
        
        Returns:
            Dict de {field_name: FieldMatch ou None}
        """
        results = {}
        
        for field_name, field_info in fields.items():
            try:
                match = await self.match(
                    field_name=field_name,
                    sample_values=field_info.get("sample_values"),
                    domain=domain,
                    field_type=field_info.get("type"),
                    additional_context=additional_context
                )
                results[field_name] = match
                
            except Exception as e:
                logger.error(f"Error matching field '{field_name}': {e}")
                results[field_name] = None
        
        return results


__all__ = [
    "RobustFieldMatcher",
    "FieldMatch",
    "MatchSource",
]

