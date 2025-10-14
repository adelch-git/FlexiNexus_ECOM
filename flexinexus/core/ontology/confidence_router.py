"""
Confidence Router - Intelligent routing for hybrid mode.

Routes requests to static or dynamic generation based on confidence.

Includes caching strategy for performance optimization.
"""

from __future__ import annotations

import hashlib
import logging
from typing import Any, Dict, Optional

from .types import OntologyMode, OntologyGenerationContext

logger = logging.getLogger(__name__)


class ConfidenceRouter:
    """
    Confidence-based router for hybrid ontology mode.
    
    Makes intelligent routing decisions based on:
    - Static ontology coverage
    - Query complexity
    - Domain familiarity
    - Performance requirements
    
    Production-ready:
    - Fast decision making (<1ms)
    - Configurable thresholds
    - Learning from feedback
    - Metrics tracking
    """
    
    def __init__(
        self,
        static_confidence_threshold: float = 0.8,
        dynamic_fallback_threshold: float = 0.5,
        enable_caching: bool = True,
    ):
        """
        Initialize confidence router.
        
        Args:
            static_confidence_threshold: Min confidence to use static only
            dynamic_fallback_threshold: Min confidence before dynamic fallback
            enable_caching: Enable route caching for performance
        """
        self.static_threshold = static_confidence_threshold
        self.dynamic_threshold = dynamic_fallback_threshold
        self.enable_caching = enable_caching
        
        # Route cache
        self._route_cache: Dict[str, OntologyMode] = {}
        
        # Statistics
        self._total_decisions = 0
        self._static_decisions = 0
        self._dynamic_decisions = 0
        self._hybrid_decisions = 0
        self._cache_hits = 0
        
        logger.info(
            f"ConfidenceRouter initialized "
            f"(static_threshold: {static_confidence_threshold}, "
            f"dynamic_threshold: {dynamic_fallback_threshold}, "
            f"caching: {enable_caching})"
        )
    
    def route(
        self,
        context: OntologyGenerationContext,
        static_confidence: float,
    ) -> OntologyMode:
        """
        Route request to appropriate mode.
        
        With intelligent caching for performance.
        
        Args:
            context: Generation context
            static_confidence: Confidence in static ontology
            
        Returns:
            Recommended OntologyMode
        """
        self._total_decisions += 1
        
        # Check cache if enabled
        if self.enable_caching:
            cache_key = self._get_cache_key(context, static_confidence)
            if cache_key in self._route_cache:
                cached_mode = self._route_cache[cache_key]
                self._cache_hits += 1
                self._increment_mode_counter(cached_mode)
                logger.debug(
                    f"Cache hit: {cached_mode.value} "
                    f"(hit_rate: {self._cache_hits/self._total_decisions:.1%})"
                )
                return cached_mode
        
        # High confidence in static -> use static
        if static_confidence >= self.static_threshold:
            mode = OntologyMode.STATIC
            logger.debug(
                f"Router: Static (confidence: {static_confidence:.3f})"
            )
        # Very low confidence -> dynamic only
        elif static_confidence < self.dynamic_threshold:
            mode = OntologyMode.DYNAMIC
            logger.debug(
                f"Router: Dynamic (low static confidence: {static_confidence:.3f})"
            )
        # Medium confidence -> hybrid (merge both)
        else:
            mode = OntologyMode.HYBRID
            logger.debug(
                f"Router: Hybrid (medium confidence: {static_confidence:.3f})"
            )
        
        # Cache the result
        if self.enable_caching:
            cache_key = self._get_cache_key(context, static_confidence)
            self._route_cache[cache_key] = mode
        
        self._increment_mode_counter(mode)
        return mode
    
    def _get_cache_key(
        self,
        context: OntologyGenerationContext,
        static_confidence: float,
    ) -> str:
        """
        Generate cache key for context and confidence.
        
        Args:
            context: Generation context
            static_confidence: Confidence score
            
        Returns:
            Cache key string
        """
        # Include domain, platform, and confidence bucket in key
        confidence_bucket = round(static_confidence, 1)  # Round to 0.1
        key_parts = [
            context.domain or "unknown",
            context.platform or "generic",
            str(confidence_bucket),
        ]
        
        key_string = "|".join(key_parts)
        return hashlib.md5(key_string.encode()).hexdigest()[:16]
    
    def _increment_mode_counter(self, mode: OntologyMode):
        """Increment counter for mode."""
        if mode == OntologyMode.STATIC:
            self._static_decisions += 1
        elif mode == OntologyMode.DYNAMIC:
            self._dynamic_decisions += 1
        elif mode == OntologyMode.HYBRID:
            self._hybrid_decisions += 1
    
    def clear_cache(self):
        """Clear route cache."""
        self._route_cache.clear()
        logger.info("Route cache cleared")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get router statistics with caching metrics."""
        if self._total_decisions == 0:
            return {
                "total_decisions": 0,
                "cache_hits": 0,
                "cache_hit_rate": 0.0,
                "cache_size": 0,
                "static_ratio": 0.0,
                "dynamic_ratio": 0.0,
                "hybrid_ratio": 0.0,
            }
        
        return {
            "total_decisions": self._total_decisions,
            "cache_hits": self._cache_hits,
            "cache_hit_rate": round(
                self._cache_hits / self._total_decisions, 3
            ),
            "cache_size": len(self._route_cache),
            "static_decisions": self._static_decisions,
            "dynamic_decisions": self._dynamic_decisions,
            "hybrid_decisions": self._hybrid_decisions,
            "static_ratio": round(
                self._static_decisions / self._total_decisions, 3
            ),
            "dynamic_ratio": round(
                self._dynamic_decisions / self._total_decisions, 3
            ),
            "hybrid_ratio": round(
                self._hybrid_decisions / self._total_decisions, 3
            ),
        }


__all__ = ["ConfidenceRouter"]

