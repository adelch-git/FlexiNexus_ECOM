"""
Domain-Guided Schema Analyzer - Intelligent field analysis with domain context.

Bridges SchemaToOntologyGenerator with RobustFieldMatcher to provide
intelligent field semantic detection using multi-level intelligence.

ZÉRO DUPLICATION:
- Utilise RobustFieldMatcher existant
- S'intègre avec SchemaToOntologyGenerator existant
- Pure orchestration et bridge
"""

import logging
from typing import Any, Dict, List, Optional, Union

from flexinexus.core.types import DomainType
from flexinexus.core.ontology.universal_core import CoreSemantic
from flexinexus.packs.ecommerce.ecommerce_pack import ECommerceSemantic
from flexinexus.core.intelligence.integration import (
    RobustFieldMatcher,
    FieldMatch,
    MatchSource,
)

# Type alias for backward compatibility: accepts Core, Pack, or generic string
FieldSemantic = Union[CoreSemantic, ECommerceSemantic, str]

logger = logging.getLogger(__name__)


class DomainGuidedAnalyzer:
    """
    Analyseur guidé par domaine pour détection sémantique de champs.
    
    Bridge entre SchemaToOntologyGenerator et RobustFieldMatcher.
    Apporte l'intelligence multi-niveaux à la génération d'ontologies.
    
    Features:
    - Detection déterministe (detect_field_semantic)
    - Pattern matching avancé
    - Context analysis (si sample values disponibles)
    - Consensus multi-sources
    
    ZÉRO duplication - Pure integration.
    """
    
    def __init__(self):
        self.matcher = RobustFieldMatcher()
        self._cache: Dict[str, FieldMatch] = {}
    
    async def analyze_field(
        self,
        field_name: str,
        field_info: Dict[str, Any],
        domain: DomainType,
        sample_values: Optional[List[Any]] = None,
        entity_context: Optional[Dict[str, Any]] = None
    ) -> FieldMatch:
        """
        Analyse un champ avec intelligence multi-niveaux.
        
        Args:
            field_name: Nom du champ
            field_info: Info du champ (type, required, etc.)
            domain: Domaine pour contexte
            sample_values: Valeurs d'échantillon (optionnel)
            entity_context: Contexte de l'entité (optionnel)
        
        Returns:
            FieldMatch avec type sémantique et confiance
        """
        # Cache key
        cache_key = f"{domain.value}:{field_name}"
        if cache_key in self._cache:
            return self._cache[cache_key]
        
        # Build context
        additional_context = {}
        if entity_context:
            additional_context.update(entity_context)
        if field_info:
            additional_context["field_type"] = field_info.get("type")
            additional_context["required"] = field_info.get("required", False)
        
        # Use RobustFieldMatcher
        try:
            match = await self.matcher.match(
                field_name=field_name,
                sample_values=sample_values,
                domain=domain,
                field_type=field_info.get("type") if field_info else None,
                additional_context=additional_context
            )
            
            if match:
                # Cache successful match
                self._cache[cache_key] = match
                
                logger.debug(
                    f"Field '{field_name}' matched: {match.semantic_type.value} "
                    f"(confidence: {match.confidence:.2f}, source: {match.source.value})"
                )
                
                return match
            else:
                # No match found - return UNKNOWN with low confidence
                logger.debug(f"No match found for field '{field_name}'")
                from flexinexus.core.intelligence.integration import FieldMatch, MatchSource
                return FieldMatch(
                    field_name=field_name,
                    semantic_type=FieldSemantic.UNKNOWN,
                    confidence=0.0,
                    source=MatchSource.DETERMINISTIC,
                    reasoning=["No patterns matched"]
                )
        
        except Exception as e:
            logger.error(f"Error analyzing field '{field_name}': {e}")
            # Return UNKNOWN on error
            return FieldMatch(
                field_name=field_name,
                semantic_type=FieldSemantic.UNKNOWN,
                confidence=0.0,
                source=MatchSource.DETERMINISTIC,
                reasoning=[f"Analysis error: {str(e)}"]
            )
    
    async def analyze_fields_batch(
        self,
        fields: Dict[str, Dict[str, Any]],
        domain: DomainType,
        entity_context: Optional[Dict[str, Any]] = None,
        sample_values_map: Optional[Dict[str, List[Any]]] = None  # NEW: PHASE 3C
    ) -> Dict[str, FieldMatch]:
        """
        Analyse plusieurs champs en batch.
        
        Args:
            fields: Dict de {field_name: field_info}
            domain: Domaine pour contexte
            entity_context: Contexte de l'entité
            sample_values_map: Optional dict de {field_name: [sample_values]} (PHASE 3C)
        
        Returns:
            Dict de {field_name: FieldMatch}
        """
        results = {}
        
        for field_name, field_info in fields.items():
            try:
                # Get sample values for this field if available
                sample_values = None
                if sample_values_map and field_name in sample_values_map:
                    sample_values = sample_values_map[field_name]
                    logger.debug(f"Using {len(sample_values)} sample values for field '{field_name}'")
                
                match = await self.analyze_field(
                    field_name=field_name,
                    field_info=field_info,
                    domain=domain,
                    sample_values=sample_values,  # NEW: PHASE 3C - Use real sample values!
                    entity_context=entity_context
                )
                results[field_name] = match
            except Exception as e:
                logger.error(f"Error analyzing field '{field_name}': {e}")
                results[field_name] = FieldMatch(
                    field_name=field_name,
                    semantic_type=FieldSemantic.UNKNOWN,
                    confidence=0.0,
                    source=MatchSource.DETERMINISTIC,
                    reasoning=[f"Batch analysis error: {str(e)}"]
                )
        
        return results
    
    def get_statistics(self) -> Dict[str, Any]:
        """Retourne des statistiques sur l'analyseur."""
        return {
            "cache_size": len(self._cache),
            "matcher_config": {
                "min_confidence": self.matcher.min_confidence,
                "consensus_enabled": True,
            }
        }
    
    def clear_cache(self) -> None:
        """Vide le cache."""
        self._cache.clear()


__all__ = ["DomainGuidedAnalyzer"]

