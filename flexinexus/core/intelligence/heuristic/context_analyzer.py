"""
Context Analyzer - Analyse de contexte depuis sample data.

Analyse les valeurs d'échantillon pour inférer le type sémantique d'un champ:
- Détection de patterns dans les valeurs
- Statistiques (nulls, uniques, distributions)
- Validation avec types connus

ZÉRO DUPLICATION:
- Utilise FieldSemantic existant
- Utilise FIELD_PATTERNS existant pour validation
- Pure analyse contextuelle (pas de détection nom de champ)
"""

import logging
import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set, Union
from urllib.parse import urlparse

from flexinexus.core.types import DomainType
from flexinexus.core.ontology.universal_core import CoreSemantic
from flexinexus.packs.ecommerce.ecommerce_pack import ECommerceSemantic

# Type alias for backward compatibility: accepts Core, Pack, or generic string  
FieldSemantic = Union[CoreSemantic, ECommerceSemantic, str]

# Import enums for dictionary keys (cannot use Union as enum)
CoreEnum = CoreSemantic
ECommerceEnum = ECommerceSemantic

logger = logging.getLogger(__name__)


@dataclass
class ContextAnalysis:
    """Résultat d'analyse contextuelle d'un champ."""
    
    # Statistiques de base
    total_count: int = 0
    null_count: int = 0
    unique_count: int = 0
    
    # Types détectés
    detected_types: Set[str] = field(default_factory=set)
    dominant_type: Optional[str] = None
    
    # Patterns détectés dans les valeurs
    value_patterns: List[str] = field(default_factory=list)
    
    # Inférences sémantiques possibles
    semantic_candidates: Dict[FieldSemantic, float] = field(default_factory=dict)
    
    # Statistiques avancées (pour numériques)
    numeric_stats: Optional[Dict[str, float]] = None
    
    # Exemples de valeurs
    sample_values: List[Any] = field(default_factory=list)
    
    @property
    def null_ratio(self) -> float:
        """Ratio de valeurs nulles."""
        if self.total_count == 0:
            return 0.0
        return self.null_count / self.total_count
    
    @property
    def uniqueness_ratio(self) -> float:
        """Ratio d'unicité des valeurs."""
        if self.total_count == 0:
            return 0.0
        return self.unique_count / self.total_count
    
    def get_best_semantic(self) -> Optional[FieldSemantic]:
        """Retourne le meilleur candidat sémantique."""
        if not self.semantic_candidates:
            return None
        return max(self.semantic_candidates.items(), key=lambda x: x[1])[0]


class ContextAnalyzer:
    """
    Analyseur de contexte pour détection sémantique via sample data.
    
    Analyse les valeurs d'échantillon pour inférer le type sémantique.
    ZÉRO duplication - Pure analyse contextuelle.
    """
    
    def __init__(self, max_samples: int = 100):
        self.max_samples = max_samples
        
        # Patterns de détection par valeur (use CoreEnum/ECommerceEnum for dict keys)
        self._value_patterns = {
            CoreEnum.ID: [
                (r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$', 0.9),  # UUID
                (r'^\d{6,}$', 0.7),  # Numeric ID
                (r'^[A-Z0-9]{6,}$', 0.8),  # Alphanumeric ID
            ],
            ECommerceEnum.PRICE: [
                (r'^\d+\.\d{2}$', 0.9),  # Decimal price
                (r'^\d+$', 0.6),  # Integer price
            ],
            CoreEnum.CURRENCY: [
                (r'^[A-Z]{3}$', 0.95),  # ISO currency code (USD, EUR, etc.)
                (r'^[$€£¥]$', 0.9),  # Currency symbols
            ],
            ECommerceEnum.IMAGE: [
                (r'^https?://.*\.(jpg|jpeg|png|gif|webp)(\?.*)?$', 0.95),  # Image URL
                (r'^/.*\.(jpg|jpeg|png|gif|webp)$', 0.9),  # Relative image path
            ],
            ECommerceEnum.RATING: [
                (r'^[0-5](\.[0-9])?$', 0.8),  # Rating 0-5
                (r'^[0-9]{1,2}%$', 0.7),  # Percentage rating
            ],
        }
    
    async def analyze(
        self,
        field_name: str,
        sample_values: List[Any],
        domain: DomainType,
        additional_context: Optional[Dict[str, Any]] = None
    ) -> ContextAnalysis:
        """
        Analyse un champ basé sur ses valeurs d'échantillon.
        
        Args:
            field_name: Nom du champ (pour contexte uniquement)
            sample_values: Valeurs d'échantillon
            domain: Domaine pour contexte
            additional_context: Contexte additionnel
        
        Returns:
            ContextAnalysis avec inférences sémantiques
        """
        analysis = ContextAnalysis()
        
        # Limiter les échantillons
        samples = sample_values[:self.max_samples]
        analysis.total_count = len(samples)
        
        if not samples:
            logger.debug(f"No samples for field '{field_name}'")
            return analysis
        
        # 1. Statistiques de base
        non_null_values = [v for v in samples if v is not None and v != ""]
        analysis.null_count = len(samples) - len(non_null_values)
        analysis.unique_count = len(set(str(v) for v in non_null_values))
        
        if not non_null_values:
            logger.debug(f"All values null for field '{field_name}'")
            return analysis
        
        # 2. Détection de types Python
        type_counts = Counter(type(v).__name__ for v in non_null_values)
        analysis.detected_types = set(type_counts.keys())
        analysis.dominant_type = type_counts.most_common(1)[0][0]
        
        # 3. Échantillons pour inspection
        analysis.sample_values = non_null_values[:10]
        
        # 4. Analyse selon type dominant
        if analysis.dominant_type in ['int', 'float']:
            await self._analyze_numeric(non_null_values, analysis)
        elif analysis.dominant_type == 'str':
            await self._analyze_string(non_null_values, analysis, field_name)
        elif analysis.dominant_type == 'bool':
            self._analyze_boolean(non_null_values, analysis)
        
        logger.debug(
            f"Context analysis for '{field_name}': "
            f"{len(analysis.semantic_candidates)} candidates, "
            f"best: {analysis.get_best_semantic()}"
        )
        
        return analysis
    
    async def _analyze_numeric(
        self,
        values: List[Any],
        analysis: ContextAnalysis
    ) -> None:
        """Analyse des valeurs numériques."""
        try:
            numeric_values = [float(v) for v in values if v is not None]
            
            if not numeric_values:
                return
            
            # Statistiques numériques
            analysis.numeric_stats = {
                "min": min(numeric_values),
                "max": max(numeric_values),
                "mean": sum(numeric_values) / len(numeric_values),
                "count": len(numeric_values)
            }
            
            min_val = analysis.numeric_stats["min"]
            max_val = analysis.numeric_stats["max"]
            
            # Inférence basée sur range
            if 0 <= min_val <= max_val <= 5 and max_val > 1:
                # Probablement un rating
                analysis.semantic_candidates[ECommerceEnum.RATING] = 0.8
            elif 0 <= min_val and max_val > 10:
                # Pourrait être un prix
                analysis.semantic_candidates[ECommerceEnum.PRICE] = 0.6
            elif min_val >= 0 and max_val <= 1000000:
                # Pourrait être stock/quantity
                analysis.semantic_candidates[ECommerceEnum.STOCK] = 0.5
            
            # Check for reviews count (usually larger numbers)
            if min_val >= 0 and max_val > 100:
                analysis.semantic_candidates[ECommerceEnum.REVIEWS] = 0.5
                
        except (ValueError, TypeError) as e:
            logger.debug(f"Error analyzing numeric values: {e}")
    
    async def _analyze_string(
        self,
        values: List[str],
        analysis: ContextAnalysis,
        field_name: str
    ) -> None:
        """Analyse des valeurs string."""
        str_values = [str(v) for v in values if v]
        
        if not str_values:
            return
        
        # Calculer longueurs moyennes
        avg_length = sum(len(v) for v in str_values) / len(str_values)
        max_length = max(len(v) for v in str_values)
        
        # 1. Tester patterns de valeur
        for semantic, patterns in self._value_patterns.items():
            matches = 0
            for value in str_values[:20]:  # Test sur 20 échantillons max
                for pattern, confidence in patterns:
                    if re.match(pattern, str(value), re.IGNORECASE):
                        matches += 1
                        break
            
            if matches > 0:
                match_ratio = matches / min(len(str_values), 20)
                if match_ratio >= 0.5:  # Au moins 50% de matches
                    analysis.semantic_candidates[semantic] = match_ratio * 0.9
        
        # 2. Détection basée sur contenu
        # URLs
        url_count = sum(1 for v in str_values[:20] if self._is_url(v))
        if url_count / min(len(str_values), 20) > 0.7:
            if any('image' in v.lower() or v.lower().endswith(('.jpg', '.png', '.gif', '.webp'))
                   for v in str_values[:10]):
                analysis.semantic_candidates[ECommerceEnum.IMAGE] = 0.85
            else:
                analysis.value_patterns.append("url")
        
        # 3. Inférence basée sur longueur
        if avg_length > 100 and max_length > 200:
            # Probablement une description
            analysis.semantic_candidates[CoreEnum.DESCRIPTION] = 0.7
        elif avg_length < 50 and analysis.uniqueness_ratio > 0.8:
            # Probablement un title/name
            analysis.semantic_candidates[CoreEnum.TITLE] = 0.6
        
        # 4. Vérifier si c'est un code ISO currency
        if all(len(str(v)) == 3 and str(v).isupper() and str(v).isalpha() 
               for v in str_values[:10]):
            analysis.semantic_candidates[CoreEnum.CURRENCY] = 0.9
        
        # 5. Check for category-like values
        if analysis.uniqueness_ratio < 0.3 and avg_length < 50:
            # Peu de valeurs uniques, court → probablement catégorie/tag
            analysis.semantic_candidates[ECommerceEnum.CATEGORY] = 0.6
    
    def _analyze_boolean(
        self,
        values: List[bool],
        analysis: ContextAnalysis
    ) -> None:
        """Analyse des valeurs booléennes."""
        # Boolean souvent pour availability, in_stock, etc.
        analysis.semantic_candidates[ECommerceEnum.AVAILABILITY] = 0.7
    
    def _is_url(self, value: str) -> bool:
        """Vérifie si une valeur est une URL."""
        try:
            result = urlparse(str(value))
            return all([result.scheme, result.netloc]) or str(value).startswith('/')
        except Exception:
            return False


__all__ = ["ContextAnalyzer", "ContextAnalysis"]

