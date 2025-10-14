"""
Semantic Models for Enhanced Adapter Generation.

Enrichit les modèles de génération d'adapters avec des informations sémantiques
provenant du DomainGuidedAnalyzer et RobustFieldMatcher.

ZÉRO duplication - Pure extension des modèles existants.
"""

from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field

from flexinexus.core.types import DomainType
from flexinexus.core.ontology.universal_core import CoreSemantic
from flexinexus.packs.ecommerce.ecommerce_pack import ECommerceSemantic

# Type alias for backward compatibility: accepts Core, Pack, or generic string
FieldSemantic = Union[CoreSemantic, ECommerceSemantic, str]


class SemanticFieldInfo(BaseModel):
    """
    Informations sémantiques enrichies pour un champ d'API.
    
    Contient les résultats d'analyse du DomainGuidedAnalyzer/RobustFieldMatcher.
    """
    
    field_name: str = Field(..., description="Nom original du champ dans l'API")
    semantic_type: FieldSemantic = Field(..., description="Type sémantique détecté")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confiance de la détection")
    match_source: str = Field(..., description="Source de la détection (deterministic, pattern_match, etc.)")
    reasoning: List[str] = Field(default_factory=list, description="Raisons de la détection")
    
    # Type information
    api_type: Optional[str] = Field(None, description="Type de donnée dans l'API (string, number, etc.)")
    required: bool = Field(False, description="Champ requis ou optionnel")
    
    # Importance
    importance: float = Field(..., ge=0.0, le=1.0, description="Importance du champ")
    
    # Suggested mapping
    suggested_python_name: Optional[str] = Field(None, description="Nom suggéré en Python")
    
    def get_python_name(self) -> str:
        """Retourne le nom Python suggéré ou génère un depuis field_name."""
        if self.suggested_python_name:
            return self.suggested_python_name
        
        # Conversion simple: snake_case
        return self.field_name.replace("-", "_").replace(" ", "_").lower()
    
    def get_semantic_comment(self) -> str:
        """Génère un commentaire Python expliquant la détection sémantique."""
        source_str = self.match_source.replace("_", " ").title()
        confidence_str = f"{self.confidence:.0%}"
        
        comment = f"{self.semantic_type.value.title()} field (confidence: {confidence_str}, source: {source_str})"
        
        if self.reasoning:
            comment += f" - {self.reasoning[0]}"
        
        return comment


class EntitySemanticInfo(BaseModel):
    """
    Informations sémantiques pour une entité complète.
    
    Représente une entité (Product, User, etc.) avec tous ses champs analysés.
    """
    
    entity_name: str = Field(..., description="Nom de l'entité")
    fields: Dict[str, SemanticFieldInfo] = Field(default_factory=dict, description="Champs analysés")
    is_primary: bool = Field(False, description="Entité principale (ex: Product)")
    semantic_coverage: float = Field(..., ge=0.0, le=1.0, description="Couverture sémantique")
    
    def get_core_fields(self, min_importance: float = 0.7) -> List[SemanticFieldInfo]:
        """Retourne les champs core (haute importance)."""
        return [
            field_info 
            for field_info in self.fields.values() 
            if field_info.importance >= min_importance
        ]
    
    def get_fields_by_semantic_type(self, semantic_type: FieldSemantic) -> List[SemanticFieldInfo]:
        """Retourne tous les champs d'un type sémantique donné."""
        return [
            field_info 
            for field_info in self.fields.values() 
            if field_info.semantic_type == semantic_type
        ]
    
    def has_semantic_type(self, semantic_type: FieldSemantic) -> bool:
        """Vérifie si l'entité a un champ de ce type sémantique."""
        return any(f.semantic_type == semantic_type for f in self.fields.values())


class EnrichedGenerationContext(BaseModel):
    """
    Contexte enrichi pour la génération d'adapters.
    
    Combine les infos de base (URL, auth, etc.) avec les infos sémantiques.
    """
    
    # Base info (existant)
    api_name: str
    base_url: str
    auth_type: str = "none"
    pagination_type: str = "none"
    
    # Semantic info (NOUVEAU)
    domain: Optional[DomainType] = None
    primary_entity: Optional[EntitySemanticInfo] = None
    all_entities: List[EntitySemanticInfo] = Field(default_factory=list)
    semantic_coverage: float = Field(0.0, ge=0.0, le=1.0)
    
    # Quality info
    overall_confidence: float = Field(0.0, ge=0.0, le=1.0)
    
    def get_entity_by_name(self, name: str) -> Optional[EntitySemanticInfo]:
        """Récupère une entité par son nom."""
        for entity in self.all_entities:
            if entity.entity_name.lower() == name.lower():
                return entity
        return None
    
    def get_all_semantic_fields(self) -> List[SemanticFieldInfo]:
        """Retourne tous les champs sémantiques de toutes les entités."""
        all_fields = []
        for entity in self.all_entities:
            all_fields.extend(entity.fields.values())
        return all_fields
    
    def get_field_mapping_summary(self) -> Dict[FieldSemantic, int]:
        """Résumé du nombre de champs par type sémantique."""
        from collections import Counter
        
        semantic_types = [
            field.semantic_type 
            for entity in self.all_entities 
            for field in entity.fields.values()
        ]
        
        return dict(Counter(semantic_types))


__all__ = [
    "SemanticFieldInfo",
    "EntitySemanticInfo",
    "EnrichedGenerationContext",
]

