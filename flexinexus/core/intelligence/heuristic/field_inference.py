"""
Field Inference - Inférence de champs basée sur statistiques et domaine.

Combine analyse contextuelle avec règles métier par domaine pour
inférer le type sémantique d'un champ avec haute confiance.

ZÉRO DUPLICATION:
- Utilise ContextAnalysis
- Utilise FieldSemantic existant
- Utilise DomainType existant
- Pure logique d'inférence (pas de détection)
"""

import logging
from dataclasses import dataclass
from typing import Dict, List, Optional, Set, Union

from flexinexus.core.types import DomainType
from flexinexus.core.ontology.universal_core import CoreSemantic
from flexinexus.packs.ecommerce.ecommerce_pack import ECommerceSemantic

# Type alias for backward compatibility: accepts Core, Pack, or generic string
FieldSemantic = Union[CoreSemantic, ECommerceSemantic, str]

# Import enums for dictionary keys (cannot use Union as enum)
CoreEnum = CoreSemantic
ECommerceEnum = ECommerceSemantic
from .context_analyzer import ContextAnalysis

logger = logging.getLogger(__name__)


@dataclass
class InferenceResult:
    """Résultat d'inférence de type sémantique."""
    
    semantic_type: FieldSemantic
    confidence: float
    reasoning: List[str]  # Explications du raisonnement
    sources: Set[str]  # Sources d'information (context, domain_rules, stats, etc.)
    
    def __repr__(self) -> str:
        return (
            f"InferenceResult({self.semantic_type.value}, "
            f"confidence={self.confidence:.2f}, "
            f"sources={self.sources})"
        )


class FieldInference:
    """
    Moteur d'inférence de champs basé sur contexte et domaine.
    
    Utilise:
    - ContextAnalysis pour statistiques
    - Règles métier par domaine
    - Heuristiques basées sur patterns
    
    ZÉRO duplication - Pure logique d'inférence.
    """
    
    def __init__(self):
        # Règles d'inférence par domaine
        self._domain_rules = self._build_domain_rules()
        
        # Seuils de confiance
        self.high_confidence_threshold = 0.85
        self.medium_confidence_threshold = 0.65
        self.low_confidence_threshold = 0.45
    
    def infer(
        self,
        field_name: str,
        context_analysis: ContextAnalysis,
        domain: DomainType,
        additional_hints: Optional[Dict[str, any]] = None
    ) -> Optional[InferenceResult]:
        """
        Infère le type sémantique d'un champ.
        
        Args:
            field_name: Nom du champ (pour contexte)
            context_analysis: Analyse contextuelle des valeurs
            domain: Domaine pour règles spécifiques
            additional_hints: Hints additionnels
        
        Returns:
            InferenceResult ou None si pas assez confiant
        """
        if not context_analysis.semantic_candidates:
            logger.debug(f"No semantic candidates from context for '{field_name}'")
            return None
        
        # 1. Récupérer le meilleur candidat du contexte
        best_semantic = context_analysis.get_best_semantic()
        if not best_semantic:
            return None
        
        base_confidence = context_analysis.semantic_candidates[best_semantic]
        reasoning = []
        sources = {"context_analysis"}
        
        # 2. Appliquer règles du domaine
        domain_boost = self._apply_domain_rules(
            best_semantic,
            context_analysis,
            domain,
            reasoning
        )
        
        if domain_boost > 0:
            sources.add("domain_rules")
        
        # 3. Appliquer heuristiques statistiques
        stats_boost = self._apply_statistical_heuristics(
            best_semantic,
            context_analysis,
            reasoning
        )
        
        if stats_boost != 0:
            sources.add("statistical_heuristics")
        
        # 4. Vérifier cohérence avec field name (boost si cohérent)
        name_boost = self._check_name_coherence(
            field_name,
            best_semantic,
            reasoning
        )
        
        if name_boost > 0:
            sources.add("name_coherence")
        
        # 5. Calculer confiance finale
        final_confidence = min(
            1.0,
            base_confidence + domain_boost + stats_boost + name_boost
        )
        
        # Ne retourner que si confiance suffisante
        if final_confidence < self.low_confidence_threshold:
            logger.debug(
                f"Confidence too low for '{field_name}': {final_confidence:.2f}"
            )
            return None
        
        reasoning.append(f"Base confidence from context: {base_confidence:.2f}")
        reasoning.append(f"Final confidence: {final_confidence:.2f}")
        
        return InferenceResult(
            semantic_type=best_semantic,
            confidence=final_confidence,
            reasoning=reasoning,
            sources=sources
        )
    
    def _apply_domain_rules(
        self,
        semantic: FieldSemantic,
        context: ContextAnalysis,
        domain: DomainType,
        reasoning: List[str]
    ) -> float:
        """Applique règles spécifiques au domaine."""
        boost = 0.0
        
        # Récupérer règles du domaine
        rules = self._domain_rules.get(domain, {}).get(semantic, [])
        
        for rule_fn, rule_boost, rule_desc in rules:
            if rule_fn(context):
                boost += rule_boost
                reasoning.append(f"Domain rule: {rule_desc}")
        
        return min(boost, 0.2)  # Max 20% boost
    
    def _apply_statistical_heuristics(
        self,
        semantic: FieldSemantic,
        context: ContextAnalysis,
        reasoning: List[str]
    ) -> float:
        """Applique heuristiques statistiques."""
        boost = 0.0
        
        # Règle 1: Unicité élevée pour IDs
        if semantic == FieldSemantic.ID:
            if context.uniqueness_ratio > 0.95:
                boost += 0.15
                reasoning.append(f"High uniqueness ({context.uniqueness_ratio:.2%}) → ID")
        
        # Règle 2: Peu de nulls pour champs critiques
        if semantic in [FieldSemantic.ID, FieldSemantic.TITLE, FieldSemantic.PRICE]:
            if context.null_ratio < 0.1:
                boost += 0.05
                reasoning.append(f"Low null ratio ({context.null_ratio:.2%}) → critical field")
        
        # Règle 3: Range numérique pour ratings
        if semantic == FieldSemantic.RATING and context.numeric_stats:
            min_val = context.numeric_stats.get("min", 0)
            max_val = context.numeric_stats.get("max", 0)
            if 0 <= min_val <= max_val <= 5:
                boost += 0.10
                reasoning.append(f"Numeric range [{min_val}, {max_val}] → rating")
        
        # Règle 4: Type dominant cohérent
        if context.dominant_type:
            expected_type = self._expected_python_type(semantic)
            if context.dominant_type == expected_type:
                boost += 0.05
                reasoning.append(f"Type coherence: {context.dominant_type} → {semantic.value}")
        
        return min(boost, 0.25)  # Max 25% boost
    
    def _check_name_coherence(
        self,
        field_name: str,
        semantic: FieldSemantic,
        reasoning: List[str]
    ) -> float:
        """Vérifie cohérence entre nom de champ et type sémantique."""
        field_lower = field_name.lower()
        semantic_value = semantic.value.lower()
        
        # Simple keyword matching
        keywords = {
            ECommerceEnum.PRICE: ["price", "cost", "amount", "value"],
            CoreEnum.TITLE: ["title", "name", "label"],
            CoreEnum.DESCRIPTION: ["description", "desc", "details", "summary"],
            ECommerceEnum.IMAGE: ["image", "img", "picture", "photo", "thumbnail"],
            ECommerceEnum.RATING: ["rating", "score", "stars"],
            ECommerceEnum.CATEGORY: ["category", "type", "class"],
            ECommerceEnum.BRAND: ["brand", "manufacturer", "vendor"],
        }
        
        semantic_keywords = keywords.get(semantic, [])
        
        for keyword in semantic_keywords:
            if keyword in field_lower:
                reasoning.append(f"Name contains '{keyword}' → {semantic.value}")
                return 0.10
        
        return 0.0
    
    def _expected_python_type(self, semantic: FieldSemantic) -> str:
        """Retourne le type Python attendu pour un type sémantique."""
        numeric_semantics = {
            ECommerceEnum.PRICE,
            ECommerceEnum.RATING,
            ECommerceEnum.REVIEWS,
            ECommerceEnum.STOCK,
        }
        
        if semantic in numeric_semantics:
            return "float"
        elif semantic == ECommerceEnum.AVAILABILITY:
            return "bool"
        else:
            return "str"
    
    def _build_domain_rules(self) -> Dict[DomainType, Dict[FieldSemantic, List]]:
        """Construit règles d'inférence par domaine."""
        rules = {}
        
        # Règles E-COMMERCE
        rules[DomainType.ECOMMERCE] = {
            ECommerceEnum.PRICE: [
                (
                    lambda c: c.numeric_stats and c.numeric_stats.get("min", -1) >= 0,
                    0.10,
                    "Non-negative prices"
                ),
                (
                    lambda c: c.null_ratio < 0.2,
                    0.05,
                    "Few null prices (expected in e-commerce)"
                ),
            ],
            ECommerceEnum.RATING: [
                (
                    lambda c: c.numeric_stats and 0 <= c.numeric_stats.get("max", 10) <= 5,
                    0.15,
                    "Rating range 0-5"
                ),
            ],
            CoreEnum.TITLE: [
                (
                    lambda c: c.null_ratio < 0.05,
                    0.10,
                    "Product titles rarely null"
                ),
            ],
            ECommerceEnum.IMAGE: [
                (
                    lambda c: any('http' in str(v) for v in c.sample_values[:5]),
                    0.10,
                    "Image URLs present"
                ),
            ],
        }
        
        # Règles PUBLIC_PROCUREMENT
        rules[DomainType.PUBLIC_PROCUREMENT] = {
            ECommerceEnum.PRICE: [
                (
                    lambda c: c.numeric_stats and c.numeric_stats.get("min", -1) >= 0,
                    0.10,
                    "Contract values non-negative"
                ),
            ],
        }
        
        # Règles LEAD_GENERATION
        rules[DomainType.LEAD_GENERATION] = {
            CoreEnum.TITLE: [
                (
                    lambda c: c.uniqueness_ratio > 0.7,
                    0.10,
                    "Company names are unique"
                ),
            ],
        }
        
        return rules


__all__ = ["FieldInference", "InferenceResult"]

