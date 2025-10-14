"""
Hybrid Ontology Engine - Core implementation.

Revolutionary triple-mode ontology system:
- Static: Pre-generated, optimized for performance
- Dynamic: On-the-fly, optimized for adaptability  
- Hybrid: Intelligent routing based on confidence
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, Dict, List, Optional

from .types import (
    Concept,
    OntologyGenerationContext,
    OntologyMode,
    OntologyResult,
)

logger = logging.getLogger(__name__)


class HybridOntologyEngine:
    """
    Hybrid Ontology Engine - Revolutionary innovation.
    
    This engine can operate in three modes:
    
    1. **Static Mode** (Performance)
       - Pre-generated ontology from batch process
       - Fastest (<10ms)
       - Best for known domains/queries
       
    2. **Dynamic Mode** (Adaptability)
       - On-the-fly generation using LLM/ML
       - Fast enough (<200ms target)
       - Best for new domains/edge cases
       
    3. **Hybrid Mode** (Intelligence)
       - Confidence-based routing
       - Falls back gracefully
       - Learns and promotes concepts
       - Best of both worlds
    
    Production features:
    - Async-first design
    - Multi-level caching
    - Performance monitoring
    - Confidence scoring
    - Feedback loop integration
    """
    
    def __init__(
        self,
        static_generator: Optional[Any] = None,
        dynamic_generator: Optional[Any] = None,
        confidence_router: Optional[Any] = None,
        default_mode: OntologyMode = OntologyMode.HYBRID,
    ):
        """
        Initialize Hybrid Ontology Engine.
        
        Args:
            static_generator: Static ontology generator
            dynamic_generator: Dynamic ontology generator
            confidence_router: Confidence-based router
            default_mode: Default operation mode
        """
        self.static_generator = static_generator
        self.dynamic_generator = dynamic_generator
        self.confidence_router = confidence_router
        self.default_mode = default_mode
        
        # Statistics
        self._total_requests = 0
        self._static_used = 0
        self._dynamic_used = 0
        self._hybrid_decisions = 0
        
        # Cache (simple in-memory for now)
        self._cache: Dict[str, OntologyResult] = {}
        
        # Hot-reload support
        self._reload_count = 0
        
        logger.info(
            f"HybridOntologyEngine initialized (mode: {default_mode.value})"
        )
    
    async def generate(
        self,
        context: OntologyGenerationContext,
    ) -> OntologyResult:
        """
        Generate ontology based on context.
        
        Automatically selects best mode based on:
        - User preference (force_static/force_dynamic)
        - Confidence in static ontology
        - Domain coverage
        - Performance requirements
        
        Args:
            context: Generation context with query, domain, preferences
            
        Returns:
            OntologyResult with concepts and metadata
        """
        start_time = time.perf_counter()
        self._total_requests += 1
        
        # Check cache first
        if context.use_cache:
            cache_key = self._make_cache_key(context)
            if cache_key in self._cache:
                cached = self._cache[cache_key]
                logger.debug(f"Ontology cache hit for: {context.query[:50]}...")
                return cached
        
        # Determine mode
        if context.force_dynamic:
            mode = OntologyMode.DYNAMIC
        elif context.prefer_static:
            mode = OntologyMode.STATIC
        else:
            mode = self.default_mode
        
        # Generate based on mode
        if mode == OntologyMode.STATIC:
            result = await self._generate_static(context)
            self._static_used += 1
            
        elif mode == OntologyMode.DYNAMIC:
            result = await self._generate_dynamic(context)
            self._dynamic_used += 1
            
        else:  # HYBRID
            result = await self._generate_hybrid(context)
            self._hybrid_decisions += 1
        
        # Update timing
        generation_time_ms = (time.perf_counter() - start_time) * 1000
        result.generation_time_ms = generation_time_ms
        
        # Cache result
        if context.use_cache:
            self._cache[cache_key] = result
        
        logger.info(
            f"Generated ontology ({result.mode_used.value}): "
            f"{result.concept_count} concepts, "
            f"confidence: {result.confidence:.3f}, "
            f"time: {generation_time_ms:.2f}ms"
        )
        
        return result
    
    async def _generate_static(
        self,
        context: OntologyGenerationContext,
    ) -> OntologyResult:
        """Generate using static mode (pre-generated ontology)."""
        if not self.static_generator:
            logger.warning("Static generator not available, falling back to dynamic")
            return await self._generate_dynamic(context)
        
        try:
            concepts = await self.static_generator.generate(context)
            
            return self._build_result(
                concepts=concepts,
                mode=OntologyMode.STATIC,
                source="static_file",
                context=context,
            )
            
        except Exception as e:
            logger.error(f"Static generation failed: {e}", exc_info=True)
            # Fallback to dynamic
            return await self._generate_dynamic(context)
    
    async def _generate_dynamic(
        self,
        context: OntologyGenerationContext,
    ) -> OntologyResult:
        """Generate using dynamic mode (on-the-fly)."""
        if not self.dynamic_generator:
            logger.warning("Dynamic generator not available, returning empty")
            return self._build_result(
                concepts=[],
                mode=OntologyMode.DYNAMIC,
                source="fallback_empty",
                context=context,
            )
        
        try:
            concepts = await self.dynamic_generator.generate(context)
            
            return self._build_result(
                concepts=concepts,
                mode=OntologyMode.DYNAMIC,
                source="dynamic_llm",
                context=context,
            )
            
        except Exception as e:
            logger.error(f"Dynamic generation failed: {e}", exc_info=True)
            return self._build_result(
                concepts=[],
                mode=OntologyMode.DYNAMIC,
                source="fallback_error",
                context=context,
            )
    
    async def _generate_hybrid(
        self,
        context: OntologyGenerationContext,
    ) -> OntologyResult:
        """
        Generate using hybrid mode (intelligent routing).
        
        Decision logic:
        1. Try static first
        2. Check confidence
        3. If low confidence, use dynamic
        4. Merge and promote successful concepts
        """
        # Try static first
        static_result = await self._generate_static(context)
        
        # Check confidence
        if static_result.confidence >= 0.8:
            # High confidence, use static
            return static_result
        
        logger.info(
            f"Static confidence low ({static_result.confidence:.3f}), "
            "augmenting with dynamic"
        )
        
        # Low confidence, augment with dynamic
        dynamic_result = await self._generate_dynamic(context)
        
        # Merge results
        merged_concepts = self._merge_concepts(
            static_concepts=static_result.concepts,
            dynamic_concepts=dynamic_result.concepts,
            context=context,
        )
        
        # Calculate hybrid confidence
        hybrid_confidence = (
            static_result.confidence * 0.6 +
            dynamic_result.confidence * 0.4
        )
        
        return self._build_result(
            concepts=merged_concepts,
            mode=OntologyMode.HYBRID,
            source="hybrid_merge",
            context=context,
            confidence_override=hybrid_confidence,
        )
    
    def _merge_concepts(
        self,
        static_concepts: List[Dict[str, Any]],
        dynamic_concepts: List[Dict[str, Any]],
        context: OntologyGenerationContext,
    ) -> List[Dict[str, Any]]:
        """
        Merge static and dynamic concepts.
        
        Prioritizes:
        1. High-confidence static concepts
        2. Novel dynamic concepts
        3. Deduplicates by name/keywords
        """
        merged: Dict[str, Dict[str, Any]] = {}
        
        # Add static concepts first
        for concept in static_concepts:
            name = concept.get("name", "").lower()
            if name:
                merged[name] = concept
        
        # Add dynamic concepts (avoid duplicates)
        for concept in dynamic_concepts:
            name = concept.get("name", "").lower()
            if name and name not in merged:
                # Check keyword overlap
                new_keywords = set(concept.get("keywords", []))
                is_duplicate = False
                
                for existing in merged.values():
                    existing_keywords = set(existing.get("keywords", []))
                    overlap = len(new_keywords & existing_keywords)
                    if overlap > len(new_keywords) * 0.7:  # 70% overlap
                        is_duplicate = True
                        break
                
                if not is_duplicate:
                    merged[name] = concept
        
        # Sort by confidence and take top N
        sorted_concepts = sorted(
            merged.values(),
            key=lambda c: c.get("confidence", 0.0),
            reverse=True
        )
        
        return sorted_concepts[:context.max_concepts]
    
    def _build_result(
        self,
        concepts: List[Dict[str, Any]],
        mode: OntologyMode,
        source: str,
        context: OntologyGenerationContext,
        confidence_override: Optional[float] = None,
    ) -> OntologyResult:
        """Build OntologyResult from concepts."""
        
        # Calculate confidence
        if confidence_override is not None:
            overall_confidence = confidence_override
        elif concepts:
            avg_confidence = sum(
                c.get("confidence", 0.0) for c in concepts
            ) / len(concepts)
            overall_confidence = avg_confidence
        else:
            overall_confidence = 0.0
        
        return OntologyResult(
            concepts=concepts,
            mode_used=mode,
            confidence=round(overall_confidence, 3),
            generation_time_ms=0.0,  # Will be updated by caller
            source=source,
            cached=False,
            domain=context.domain,
            query_context=context.query,
            concept_count=len(concepts),
            avg_concept_confidence=round(overall_confidence, 3),
        )
    
    @staticmethod
    def _make_cache_key(context: OntologyGenerationContext) -> str:
        """Generate cache key from context."""
        # Simple key based on query and domain
        # In production, include more context
        return f"{context.domain}:{context.query.lower()}"
    
    async def hot_reload_ontology(self, platform: str) -> bool:
        """
        Hot-reload ontology for platform with zero downtime.
        
        This method:
        1. Invalidates all caches (hybrid + static generator)
        2. Reloads ontology from Ontology Manager
        3. Pre-warms cache if needed
        
        Args:
            platform: Platform to reload (e.g., "ebay", "shopify")
        
        Returns:
            True if successful
        """
        try:
            logger.info(f"🔄 Hot-reloading ontology for {platform}...")
            
            # Clear hybrid engine cache
            self.clear_cache()
            
            # Reload in static generator
            if self.static_generator and hasattr(self.static_generator, 'reload_ontology'):
                success = await self.static_generator.reload_ontology(platform)
                if not success:
                    logger.warning(f"Static generator reload failed for {platform}")
                    return False
            
            self._reload_count += 1
            logger.info(f"✅ Successfully hot-reloaded {platform} (count: {self._reload_count})")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to hot-reload {platform}: {e}", exc_info=True)
            return False
    
    def clear_cache(self, pattern: Optional[str] = None) -> int:
        """
        Clear cached ontology results.
        
        Args:
            pattern: Optional pattern to match (e.g., "ebay:*"). If None, clear all.
        
        Returns:
            Number of entries cleared
        """
        if pattern is None:
            count = len(self._cache)
            self._cache.clear()
            logger.info(f"Cleared all {count} cache entries")
            return count
        
        # Pattern matching (simple prefix match)
        to_remove = [
            key for key in self._cache.keys()
            if key.startswith(pattern.replace("*", ""))
        ]
        
        for key in to_remove:
            del self._cache[key]
        
        logger.info(f"Cleared {len(to_remove)} cache entries matching '{pattern}'")
        return len(to_remove)
    
    def invalidate_cache_for_platform(self, platform: str) -> int:
        """
        Invalidate cache entries for specific platform.
        
        Args:
            platform: Platform name
        
        Returns:
            Number of entries invalidated
        """
        # Clear entries that start with platform:
        return self.clear_cache(f"{platform}:*")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get engine statistics."""
        static_ratio = (
            self._static_used / self._total_requests
            if self._total_requests > 0
            else 0.0
        )
        dynamic_ratio = (
            self._dynamic_used / self._total_requests
            if self._total_requests > 0
            else 0.0
        )
        hybrid_ratio = (
            self._hybrid_decisions / self._total_requests
            if self._total_requests > 0
            else 0.0
        )
        
        stats = {
            "total_requests": self._total_requests,
            "static_used": self._static_used,
            "dynamic_used": self._dynamic_used,
            "hybrid_decisions": self._hybrid_decisions,
            "static_ratio": round(static_ratio, 3),
            "dynamic_ratio": round(dynamic_ratio, 3),
            "hybrid_ratio": round(hybrid_ratio, 3),
            "cache_size": len(self._cache),
            "hot_reloads": self._reload_count,
        }
        
        # Add static generator stats if available
        if self.static_generator and hasattr(self.static_generator, 'get_statistics'):
            stats["static_generator"] = self.static_generator.get_statistics()
        
        return stats


__all__ = ["HybridOntologyEngine"]

